package main

import (
	"flag"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)
const WatchDir = "./tmp"

func main() {
	watchDir := flag.String("watch-dir", "./tmp", "The directory to watch for .in files.")
	flag.Parse()

	if err := setupWatcher(*watchDir); err != nil {
		log.Fatalf("Setup failed: %v", err)
	}

	watcher, err := fsnotify.NewWatcher()
	if err != nil {
		log.Fatalf("Error creating watcher: %v", err)
	}
	defer watcher.Close()

	err = watcher.Add(*watchDir)
	if err != nil {
		log.Fatalf("Error adding watcher to directory %s: %v", *watchDir, err)
	}

	for {
		select {
		case event, ok := <-watcher.Events:
			if !ok {
				return
			}

			// Rule 1: Only process files with extension .in
			if event.Op&fsnotify.Create == fsnotify.Create && strings.HasSuffix(event.Name, ".in") {
				// Minimal logging: only announce the trigger
				fmt.Printf("Command detected from: %s\n", filepath.Base(event.Name))
				if err := processNewFile(event.Name); err != nil {
					log.Printf("Command execution failed: %v", err)
				}
			}

		case err, ok := <-watcher.Errors:
			if !ok {
				return
			}
			log.Printf("Watcher error: %v", err)
		}
	}
}

func setupWatcher(dir string) error {
	if err := os.MkdirAll(dir, 0755); err != nil {
		return fmt.Errorf("failed to create watch directory %s: %w", dir, err)
	}
	return nil
}

// processNewFile handles command execution with environment passthrough.
func processNewFile(filePath string) error {
	// 1. Read command from .in file
	command := ""
	if err := readCommandFromFile(filePath, &command); err != nil {
		return err
	}

	// 2. Determine file names
	baseName := filepath.Base(filePath)
	outputBaseName := baseName[:len(baseName)-len(".in")]
	outputFilePath := outputBaseName + ".out"
	errorFilePath := outputBaseName + ".err"

	// 3. Open file handlers
	outFile, err := os.OpenFile(outputFilePath, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0644)
	if err != nil {
		return fmt.Errorf("failed to create output file: %w", err)
	}
	defer outFile.Close()

	errFile, err := os.OpenFile(errorFilePath, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0644)
	if err != nil {
		return fmt.Errorf("failed to create error file: %w", err)
	}
	defer errFile.Close()

	// 4. Parse command and arguments to prevent shell injection
	// Note: This transformation assumes command and arguments are space-separated.
	// If the original shell logic was required (pipes, complex syntax), 
	// this change limits functionality but drastically improves security.
	parts := strings.Fields(command)
	if len(parts) == 0 {
		return fmt.Errorf("command string is empty after trimming")
	}

	executable := parts[0]
	args := parts[1:]

	// 5. Configure command execution (Direct binary execution)
	cmd := exec.NewCmd(executable, args...)
	
	// Pass current environment
	cmd.Env = os.Environ()

	// Capture combined output to STDOUT/STDERR and pipe to both console and file
	cmd.Stdout = io.MultiWriter(os.Stdout, outFile)
	cmd.Stderr = io.MultiWriter(os.Stdout, errFile)

	// 6. Run command
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("command execution failed: %w", err)
	}
	// 6. Capture exit code
	exitCode := cmd.ProcessState.ExitCode()

	// 7. Write exit code to respective files
	if err := appendToFile(outputFilePath, fmt.Sprintf("\n%d", exitCode)); err != nil {
		return fmt.Errorf("failed to update out file: %w", err)
	}
	if err := appendToFile(errorFilePath, fmt.Sprintf("\n%d", exitCode)); err != nil {
		return fmt.Errorf("failed to update err file: %w", err)
	}

	// 8. Cleanup: Remove the input file
	if err := os.Remove(filePath); err != nil {
		return fmt.Errorf("processed successfully, but failed to remove input file: %w", err)
	}

	return nil
}

func readCommandFromFile(filePath string, command *string) error {
	file, err := os.Open(filePath)
	if err != nil {
		return err
	}
	defer file.Close()

	data := make([]byte, 1024*1024)
	n, err := io.ReadFull(file, data)
	if err != nil && err != io.EOF && err != io.ErrUnexpectedEOF {
		return fmt.Errorf("error reading file content: %w", err)
	}
	*command = strings.TrimSpace(string(data[:n]))
	return nil
}

func appendToFile(filePath string, content string) error {
	f, err := os.OpenFile(filePath, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0644)
	if err != nil {
		return err
	}
	defer f.Close()
	_, err = f.WriteString(content)
	return err
}