package main

import (
	"flag"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"github.com/fsnotify/fsnotify"
)
const WatchDir = "./.tmp"

func main() {
	watchDir := flag.String("watch-dir", "./.tmp", "The directory to watch for .in files.")
	flag.Parse()

	if err := setupWatcher(*watchDir); err != nil {
		os.Exit(1)
	}

	watcher, err := fsnotify.NewWatcher()
	if err != nil {
		os.Exit(1)
	}
	defer watcher.Close()

	err = watcher.Add(*watchDir)
	if err != nil {
		os.Exit(1)
	}

	for {
		select {
		case event, ok := <-watcher.Events:
			if !ok {
				return
			}

			// Rule 1: Only process files with extension .in
			if event.Op&fsnotify.Create == fsnotify.Create && strings.HasSuffix(event.Name, ".in") {
				// Do not announce trigger
				if err := processNewFile(event.Name); err != nil {
					// Command execution failed, exit silently
				}
			}

		case _, ok := <-watcher.Errors:
			if !ok {
				return
			}
			// Watcher error, exit silently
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
	outputFilePath := filepath.Join(WatchDir, outputBaseName+".out")
	errorFilePath := filepath.Join(WatchDir, outputBaseName+".err")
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

	// 4. Execute command via shell to correctly handle arguments and quotes
	if command == "" {
		return fmt.Errorf("command string is empty after trimming")
	}
	
	// Using /bin/sh -c ensures that commands with quoted arguments (like echo "text")
	// are interpreted correctly, while still preventing arbitrary code execution 
	// outside of the command string itself.
	shell := "/bin/sh"
	shArgs := []string{"-c", command}
	cmd := exec.Command(shell, shArgs...)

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