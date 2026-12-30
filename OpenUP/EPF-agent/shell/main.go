package main

import (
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
	if err := setupWatcher(WatchDir); err != nil {
		log.Fatalf("Setup failed: %v", err)
	}

	fmt.Printf("✅ epf-shell watcher initialized.\n")
	fmt.Printf("➡️ Watching for new command files in: %s\n", filepath.Join("."))

	watcher, err := fsnotify.NewWatcher()
	if err != nil {
		log.Fatalf("Error creating watcher: %v", err)
	}
	defer watcher.Close()

	err = watcher.Add(WatchDir)
	if err != nil {
		log.Fatalf("Error adding watcher to directory %s: %v", WatchDir, err)
	}

	for {
		select {
		case event, ok := <-watcher.Events:
			if !ok {
				return
			}

			// Rule 1: Only process files with extension .in
			if event.Op&fsnotify.Create == fsnotify.Create && strings.HasSuffix(event.Name, ".in") {
				fmt.Printf("\n--- 🚀 New Command File Detected: %s ---\n", filepath.Base(event.Name))

				if err := processNewFile(event.Name); err != nil {
					log.Printf("❌ Fatal Error during execution for %s: %v", event.Name, err)
				}
			}

		case err, ok := <-watcher.Errors:
			if !ok {
				return
			}
			log.Printf("⚠️ Watcher Error: %v", err)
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
	// Remove .in extension to get the base name for output files
	outputBaseName := baseName[:len(baseName)-len(".in")]
	outputFilePath := outputBaseName + ".out"
	errorFilePath := outputBaseName + ".err"

	fmt.Printf("🛠️  -> Command: %s\n", command)
	fmt.Printf("➡️  -> Output path: %s\n", outputFilePath)
	fmt.Printf("❌  -> Error path: %s\n", errorFilePath)

	// 3. Open file handlers for writing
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

	// 4. Configure command output to go to both console and file
	cmd := exec.NewCmd("/bin/sh", "-c", command)
	
	// *** KEY CHANGE: Pass current process environment variables ***
	cmd.Env = os.Environ()

	cmd.Stdout = io.MultiWriter(os.Stdout, outFile) // Terminal AND Output File
	cmd.Stderr = io.MultiWriter(os.Stdout, errFile) // Terminal AND Error File

	fmt.Println("--- Executing Command ---")
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("command execution failed: %w", err)
	}
	fmt.Println("------------------------")

	// 5. Capture exit code
	exitCode := cmd.ProcessState.ExitCode()

	// 6. Write exit code to respective files
	if err := appendToFile(outputFilePath, fmt.Sprintf("\n%d", exitCode)); err != nil {
		return fmt.Errorf("failed to update out file: %w", err)
	}
	if err := appendToFile(errorFilePath, fmt.Sprintf("\n%d", exitCode)); err != nil {
		return fmt.Errorf("failed to update err file: %w", err)
	}

	// 7. Cleanup: Remove the input file
	if err := os.Remove(filePath); err != nil {
		return fmt.Errorf("processed successfully, but failed to remove input file: %w", err)
	}

	fmt.Println("\n✅ Execution complete. Input file removed.")
	return nil
}

// readCommandFromFile reads the command content.
func readCommandFromFile(filePath string, command *string) error {
	file, err := os.Open(filePath)
	if err != nil {
		return err
	}
	defer file.Close()

	// Reading up to 1MB of command content.
	data := make([]byte, 1024*1024)
	n, err := io.ReadFull(file, data)
	if err != nil && err != io.EOF && err != io.ErrUnexpectedEOF {
		return fmt.Errorf("error reading file content: %w", err)
	}
	*command = strings.TrimSpace(string(data[:n]))
	return nil
}

// appendToFile handles adding the exit code to the specified file.
func appendToFile(filePath string, content string) error {
	// Open in append mode
	f, err := os.OpenFile(filePath, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0644)
	if err != nil {
		return err
	}
	defer f.Close()

	_, err = f.WriteString(content)
	return err
}