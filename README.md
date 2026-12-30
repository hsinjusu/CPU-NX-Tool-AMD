AMD CPU NX Validation Tool

Linux-based CPU Security Feature Validation & Test Automation
1. Project Overview
The AMD CPU NX Validation Tool is a Python-based automation tool designed to validate the CPU No-Execute (NX) security feature in a Linux environment.
It integrates CPU feature detection, Linux kernel log analysis, automated result evaluation, and structured report generation to improve CPU and BIOS validation efficiency.

2. Background & Objectives
The NX (No-Execute) feature is a hardware-based security mechanism that prevents code execution from memory pages marked as non-executable.
Traditional NX validation requires manual BIOS configuration, CPU feature inspection, kernel log analysis, and test result recording.

This project aims to:

Automate CPU NX feature validation.
Verify NX Enable/Disable status.
Reduce repetitive manual operations.
Improve test consistency and traceability.
Establish a reusable CPU validation framework.

3. Key Features

Feature
Description
CPU Information Detection
Collects CPU model and feature information.
NX Flag Detection
Checks NX-related CPU feature flags.
Kernel Log Analysis
Analyzes NX-related Linux kernel messages.
Automated Validation
Compares actual results with expected NX status.
PASS/FAIL Evaluation
Automatically evaluates validation results.
Report Generation
Generates CSV, JSON, and HTML reports.

4. Validation Workflow

Configure the NX setting in BIOS.
Boot into the Linux operating system.
Collect CPU information and feature flags.
Analyze NX-related kernel messages.
Compare actual and expected results.
Evaluate PASS/FAIL status.
Generate structured test reports.
```mermaid
flowchart TD
    A[BIOS NX Enable / Disable] --> B[Boot into Ubuntu Linux]
    B --> C[CPU Information Collection]
    C --> D[CPU Flags and Kernel Log Analysis]
    D --> E[Python Validation Engine]
    E --> F{Result Evaluation}
    F -->|Match| G[PASS]
    F -->|Mismatch| H[FAIL]
    G --> I[Report Generation]
    H --> I
    I --> J[CSV / JSON / HTML]
```
5. Development Environment

Operating System:Ubuntu 24.04.4 LTS
Programming Language:Python 3
CPU Architecture:AMD x86-64
Firmware:BIOS / UEFI
Validation Method:CPU Flags & Linux Kernel Log Analysis
Report Formats:CSV / JSON / HTML
Version Control:Git / GitHub

6. Target CPU Platforms

AMD Bristol Ridge
AMD Matisse
AMD Vermeer
AMD Raphael
AMD Phoenix

7. Test Scenarios

Test Case            Validation Item
NX Enable            Verify NX-related CPU flags and kernel status when NX is enable
NX Disable           Verify NX-related CPU flags and kernel status when NX is disabled.
Result Evaluation    Compare detected status with the expected result.
Report Verification  Verify the completeness of generated test reports.

8. Repository Structure
File                     Description
cpu_nx_validation_v2.py  Main CPU NX validation program
cpu_nx_report.csv        CPU NX validation report in CSV format
cpu_nx_report.html       CPU NX validation report in HTML format
cpu_nx_report.json       CPU NX validation report in JSON format
nx_enable.csv            NX Enable test report
nx_enable.html           NX Enable HTML report
nx_disable.csv           NX Disable test report
nx_disable.html          NX Disable HTML report

README.md

Project documentation

9. Usage

Prepare an AMD CPU platform with Ubuntu Linux.
Configure the NX option in BIOS.
Boot into Ubuntu.
Run the Python validation tool.
Review the validation results and generated reports.
Repeat the validation under different NX configurations.

10. Project Benefits

Reduces repetitive manual validation tasks.
Improves CPU security feature validation efficiency.
Standardizes test result evaluation.
Enhances test result traceability.
Provides a reusable foundation for CPU validation automation.

11. Development Roadmap

Completed:
CPU information collection
NX feature flag detection
Linux kernel log analysis
Automated PASS/FAIL evaluation
CSV report generation
JSON report generation
HTML report generation

In Progress:
Automated BIOS NX configuration
Automatic system reboot
Automatic test resumption after reboot
End-to-end NX validation automation

Future Enhancement:
Intel CPU platform support
Additional CPU security feature validation
Regression testing integration

12. Technical Skills
Python | Linux | CPU Architecture | BIOS/UEFI | Kernel Log Analysis | Hardware Validation | Security Feature Validation | Test Automation

13. Author
Vicky Su
CPU / BIOS Platform Validation Engineer

Research and Technical Interests:
CPU & BIOS Validation
Platform Bring-up
Hardware Debugging
Linux Validation
Test Automation
SoC Design Verification

14. Disclaimer

This project is intended for engineering and educational purposes.
Validation results may vary depending on CPU architecture, BIOS configuration, firmware implementation, and operating system behavior.
