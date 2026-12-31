# EPF-Shell: Streamlined Command Execution Engine

A high-performance, environment-aware command execution service written in Golang. EPF-Shell is designed to be a silent, efficient worker that monitors a specific directory, processes command files, and reports the final state of the execution without custom operational logging.

**Core Requirements & Behavior**

- **Language**: Golang
- **Cross-Platform Support**: Now supports **Windows** and all **Unix-like operating systems** (e.g., Linux, macOS).
- **Watch Directory**: `./tmp`
- **Input Trigger**: Detect creation of files ending in `.in` in the watch directory.
- **Process**: The entire content of the `.in` file is executed as a shell command using the appropriate system shell (`cmd.exe` on Windows, `/bin/sh` on Unix).
- **Robust Execution**: Commands containing quoted arguments (e.g., `echo "this is a test"`) are now executed correctly by using the system's native shell, which ensures proper argument parsing.
- **Environment**: Inherits the full environment variables of the process that launched EPF-Shell, ensuring external commands function as they would in a user's typical shell session.

### 🖥️ Output & Reporting

EPF-Shell is designed for minimal operational overhead. It outputs only necessary diagnostic messages to the console and redirects all command data to dedicated files.

- **Console Output**: The console serves as a real-time proxy for the executed command's `stdout` and `stderr`.
- **Output Log (`.out`)**: Contains all `stdout` from the command, followed by the final exit code (e.g., `exit 0`).
- **Error Log (`.err`)**: Contains all `stderr` from the command, followed by the final exit code.
- **Cleanup**: The original `.in` file is deleted only after the command has fully completed and the output files are updated with the final exit code.

## 🚀 Usage

1.  **Prerequisites**: Install Go and fetch dependencies.
    ```bash
    go get github.com/fsnotify/fsnotify
    ```
2.  **Run**:
    ```bash
    go run main.go
    ```
3.  **Trigger**: Create a command file in the `./tmp` directory:
    ```bash
    echo 'ls -l /tmp' > tmp/check_dirs.in
    ```

### Project Files
- **`main.go`**: The fully configured Go source code.
- **`README.md`**: This documentation file.