# Cache Simulator

**Authors:** John N. Weaver and Diego Enriquez

---

## Python Environment Setup

Run the Cache Simulator in a Python virtual environment to keep its dependencies separate from other projects to prevent possible package conflicts.  
Create a separate virtual environment on each computer.  Due to  differences in operating systems, configurations, and installation paths, virtual environments may be incompatible between computers.


### Step 1. Verify the Python Version

Confirm that Python is installed and that the version is appropriate for the project.  The recommended development version is **Python 3.14.10**.

**Linux**

```bash
python3 --version
```

**Windows (PowerShell)**

```powershell
python --version
```

**VS Code (Linux or Windows)**

1. Open VS Code.
2. Select **Terminal → New Terminal**.
3. Run the Linux or Windows command above for your operating system.

**If Python is not installed or an older version is reported:**

1. Download Python 3.14 for your operating system from the [official Python downloads page](https://www.python.org/downloads/) and install it.
2. Close and reopen the terminal.
3. Repeat the version-check command to verify the installation.

> [!NOTE]
> You do not need to uninstall older versions of Python.

### Step 2. Create a Virtual Environment

From the project's root directory, create a virtual environment in a folder named `.venv`.  In this command, `-m venv` runs Python's built-in virtual environment module, and `.venv` names the folder that will hold the project's own Python interpreter and installed packages.

**Linux**

```bash
python3 -m venv .venv
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
```

**VS Code (Linux or Windows)**

1. Select **File → Open Folder** and open the Cache Simulator project folder.
2. Select **Terminal → New Terminal**.  The terminal opens in the project's root directory.
3. Run the Linux or Windows command above for your operating system.

### Step 3. Activate the Virtual Environment

From the project's root directory, activate the virtual environment.  Activation tells the terminal to use the project's Python interpreter and installed packages.

**Linux**

```bash
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\Activate.ps1
```

**VS Code (Linux or Windows)**

1. Press `Ctrl + Shift + P` to open the Command Palette.
2. Select **Python: Select Interpreter**.
3. Choose the interpreter located in the project's `.venv` folder.
4. Select **Terminal → New Terminal**.
5. If the new terminal prompt does not begin with `(.venv)`, run the Linux or Windows activation command above.

> [!NOTE]
> Selecting an interpreter and activating a terminal are separate actions.  VS Code activates the selected environment in new terminals automatically when the Python extension is installed and terminal environment activation is enabled.

#### Verify Activation

**Linux**

Confirm that the terminal prompt begins with `(.venv)`.

```text
(.venv) user@computer:~/cache-simulator-cs5513$
```

Check the Python version.

```bash
python --version
```

Check the interpreter's location.  The reported path should point to the project's `.venv` directory.

```bash
python -c "import sys; print(sys.executable)"
```

**Windows (PowerShell)**

Confirm that the terminal prompt begins with `(.venv)`.

```text
(.venv) PS C:\Projects\cache-simulator-cs5513>
```

Check the Python version.

```powershell
python --version
```

Check the interpreter's location.  The reported path should point to the project's `.venv` directory.

```powershell
python -c "import sys; print(sys.executable)"
```

**VS Code (Linux or Windows)**

1. Select the integrated terminal opened during activation.
2. Confirm that the terminal prompt begins with `(.venv)`.
3. Run the Linux or Windows commands above for your operating system.



### Step 4. Install Project Dependencies

> [!IMPORTANT]
> **PLACEHOLDER:** This section will be updated when the Cache Simulator's required Python packages have been finalized.

> [!NOTE]
> Required external Python packages will be listed in the `requirements.txt` file in the project's root directory. 
> The command is the same on Linux and Windows.

**Linux or Windows (PowerShell)**
```shell
python -m pip install -r requirements.txt
```

**VS Code (Linux or Windows)**

1. Select **Terminal → New Terminal**.
2. Confirm that the terminal prompt begins with `(.venv)`.
3. Run the command above.

> [!WARNING]
> Wait to run this command until a `requirements.txt` file has been added to the repository.  If the Cache Simulator uses only Python's standard library, this step will be unnecessary.

### Step 5. Run the Cache Simulator

> [!IMPORTANT]
> **PLACEHOLDER:** Execution instructions will be added after the Cache Simulator's implementation and execution requirements have been finalized.

The completed instructions will address how to start the simulator, required command-line arguments, cache configurations, input files, and simulation results.

**Linux**

*Execution instructions for Linux will be added here.*

**Windows (PowerShell)**

*Execution instructions for Windows will be added here.*

**VS Code (Linux or Windows)**

*Execution instructions for running and debugging the Cache Simulator in VS Code will be added here.*

### Step 6. Deactivate the Virtual Environment

In the terminal where the virtual environment is active, deactivate it.  The command is the same on Linux and Windows, and the `(.venv)` prefix disappears from the terminal prompt afterward.

**Linux or Windows**
```shell
deactivate
```

**VS Code (Linux or Windows)**

1. Select the integrated terminal whose prompt begins with `(.venv)`.
2. Run the command above.

> [!NOTE]
> Deactivation returns the terminal to the computer's default Python installation, which helps prevent accidentally installing another project's packages into the Cache Simulator's environment.  The virtual environment, its installed packages, and all project files remain in place for future use.

> Deactivation is optional.  It is recommended when switching between projects in the same terminal and unnecessary when closing the terminal or exiting VS Code.

### Step 7. Resuming Work in the Virtual Environment

The virtual environment remains in the project's `.venv` folder after closing the terminal, exiting VS Code, or shutting down the computer.  It does not need to be recreated unless it is deleted, becomes unusable, or must be rebuilt, and previously installed packages remain available.

When returning to the project, activate the virtual environment again.

**Linux**

Open a terminal in the project's root directory and enter:

```bash
source .venv/bin/activate
```

**Windows (PowerShell)**

Open PowerShell in the project's root directory and enter:

```powershell
.\.venv\Scripts\Activate.ps1
```

**VS Code (Windows or Linux)**

1. Open the Cache Simulator project in VS Code.
2. Select **Terminal → New Terminal**.
3. Check whether the terminal prompt begins with `(.venv)`.
4. If the environment is not active, use the appropriate Linux or Windows activation command from Step 3.

> [!NOTE]
> **Verifying the Active Environment**
>
> To verify which Python interpreter is being used, enter:
>
> ```shell
> python -c "import sys; print(sys.executable)"
> ```
>
> The reported executable path should point to the project's `.venv` directory.  Checking `python --version` alone does not confirm that the virtual environment is active because the global and virtual environments may use the same Python version.
---
