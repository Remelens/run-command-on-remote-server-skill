---
name: run-command-on-remote-server
description: Execute shell commands on a remote server via a pre‑existing Flask API. Agent must prompt user for confirmation before any execution, with extra warnings for dangerous commands.
domain: Infrastructure & Operations
subdomain: Remote Execution & Automation
tags:
  - ssh
  - remote-command
  - automation
  - flask-api
  - paramiko
  - system-administration
  - devops
version: '1.0'
author: remelens
license: MIT
nist_csf: PR.AC-3
mitre_attack: T1059.004
---

# SSH Remote Command Execution (via API)

## Overview
This skill enables an agent to run arbitrary shell commands on a remote Linux/Unix server by calling a **pre‑deployed Flask API** (typically at `http://<api-host>:5000/execute`).  
The API manages persistent SSH connections and returns stdout, stderr, and exit status.

**Key Rule**: The agent **must** present the exact command to the user and obtain explicit consent **before** invoking the API. For commands that affect storage, system state, or critical configuration, an additional, prominent warning is required.

---

## API Endpoint

### `POST /execute`
Sends a command to the remote server.

**Request** (JSON):
```json
{
  "command": "<shell command>"
}
```

**Success Response** (HTTP 200):
```json
{
  "success": true,
  "host": "<target host>",
  "command": "<executed command>",
  "stdout": "<standard output>",
  "stderr": "<standard error>",
  "exit_status": <integer>
}
```

**Error Response** (HTTP 4xx/5xx):
```json
{
  "error": "<error description>"
}
```

**Timeout**: Each command has a 30‑second execution limit.

---

## Agent Usage Workflow

1. **Receive or generate a command** to run on the remote server.
2. **Present the command to the user** – show the full command string.
3. **Wait for explicit user confirmation** (e.g., "yes"/"no").
4. **If confirmed**, send a POST request to the API with the command.
5. **Return the API response** to the user.

---

## User Confirmation & Danger Warnings

### Mandatory User Prompt
Before every call, the agent **must** display a question and 3 choices:
> *“I am about to execute the following command on `<server>`:*  
> ` <command> `  
> This <would/would not> modify the config/storage on server.
> *Do you approve? (Yes/No/Others)”*

- Yes: Confirm the command.
- No: Cancel the command.
- Others: Let the user type his own answer.

Use **harness prompt bar** if it is possible.

### High‑Risk Command Warnings
For commands that can cause data loss, configuration changes, or system impact, the agent **must** add a clear warning. Examples include (but are not limited to):

- **`rm`** (especially with `-rf`, `/*`, `~`, etc.)
- **`mv`** (overwriting or moving critical files)
- **`systemctl`** (start/stop/restart/enable/disable services)
- **`apt`, `yum`, `dnf`, `zypper`** (install, remove, upgrade packages)
- **`dd`, `mkfs`, `fdisk`** (disk operations)
- **`chmod`, `chown`** (ownership/permissions on system directories)
- **`kill`, `pkill`** (terminating processes)
- **`shutdown`, `reboot`** (system power management)

The warning must be prominent, e.g.:

> **⚠️ WARNING: This command modifies system configuration or data. Please double‑check the command and confirm its necessity.**  
> *Command: `<command>`*  
> *Continue? (yes/no)*

---

## Example Interaction

**User request**: “Check disk usage on the server.”

1. Agent generates: `df -h`
2. Agent shows: *“I will execute `df -h` on server 192.168.1.100. Approve? (yes/no)”*
3. User: `yes`
4. Agent calls API → returns JSON with stdout.
5. Agent displays the disk usage.

**User request**: “Delete the temporary logs.”

1. Agent generates: `rm -rf /var/log/temp/*`
2. Agent shows:  
   *“⚠️ WARNING: This command deletes files permanently. Command: `rm -rf /var/log/temp/*` on server 192.168.1.100. Continue? (yes/no)”*
3. User must explicitly answer before execution.

---

## Error Handling
- If the user rejects, the agent **must not** call the API and should inform the user that the action was cancelled.
- If the API returns an error (e.g., connection failure), the agent should relay the error to the user and suggest troubleshooting steps (but **not** retry automatically without re‑confirmation).

---

## Security Notes
- The API is assumed to be deployed within a trusted network and may lack authentication – the agent does not manage credentials.
- Commands are executed with the SSH user’s privileges; the agent should never attempt to escalate privileges (e.g., sudo) unless the command explicitly includes it (and the user is warned accordingly).
- The agent should **not** cache or reuse user approval; every distinct command must be separately confirmed.

---

*This skill is designed for controlled, human‑supervised automation. Always prioritize safety and transparency.*
