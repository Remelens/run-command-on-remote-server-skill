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
2. **Use Harness's built‑in interactive prompt component** to display the command to the user and collect their decision (see details below).
3. **Wait for explicit user confirmation** (via the component, e.g., choosing "Yes").
4. **If confirmed**, send a POST request to the API with the command.
5. **Return the API response** to the user.

---

## User Confirmation & Danger Warnings

### Mandatory User Prompt (via Harness Component)
Before every call, the agent **must** use Harness's interactive prompt component (e.g., a confirmation dialog) to present the command and collect the user's response. Do **not** simply print the prompt and wait for console input; instead, invoke the appropriate Harness tool (such as `ask_user` or `confirm`) that displays the message and returns the user's choice.

The prompt must include:
- The server name or IP.
- The exact command to be executed.
- An indication of whether the command is likely to modify configuration or storage (e.g., "This will modify system configuration" or "This will not modify any files").
- Three clear options: **Yes** (proceed), **No** (cancel), or **Others** (allow the user to type a custom response).

**Example prompt structure** (to be rendered by the Harness component):

> *“I am about to execute the following command on `<server>`:*  
> ` <command> `  
> This <would/would not> modify the config/storage on the server.  
> **Do you approve?**”*

The agent must then:
- If the user selects **Yes**: proceed to call the API.
- If **No**: cancel the operation and inform the user.
- If **Others**: process the user's custom input (e.g., treat as a modified command). If the custom input is a new command, the agent must re‑prompt for confirmation before executing it.

**Important**: The agent must **not** assume the user will respond in plain text; it must use the Harness UI component to capture the response.

### High‑Risk Command Warnings
For commands that can cause data loss, configuration changes, or system impact, the agent **must** add a clear warning **within the same prompt component**. Examples include (but are not limited to):

- **`rm`** (especially with `-rf`, `/*`, `~`, etc.)
- **`mv`** (overwriting or moving critical files)
- **`systemctl`** (start/stop/restart/enable/disable services)
- **`apt`, `yum`, `dnf`, `zypper`** (install, remove, upgrade packages)
- **`dd`, `mkfs`, `fdisk`** (disk operations)
- **`chmod`, `chown`** (ownership/permissions on system directories)
- **`kill`, `pkill`** (terminating processes)
- **`shutdown`, `reboot`** (system power management)

The warning must be prominent and displayed as part of the interactive prompt. Example:

> **⚠️ WARNING: This command modifies system configuration or data. Please double‑check the command and confirm its necessity.**  
> *Command: `<command>`*  
> *Continue? (Yes/No/Others)*

---

## Example Interaction (using Harness prompt)

**User request**: “Check disk usage on the server.”

1. Agent generates: `df -h`
2. Agent invokes Harness prompt component with:
   > *“I will execute `df -h` on server 192.168.1.100. This will not modify any files. Approve? (Yes/No/Others)”*
3. User selects **Yes**.
4. Agent calls API → returns JSON with stdout.
5. Agent displays the disk usage.

**User request**: “Delete the temporary logs.”

1. Agent generates: `rm -rf /var/log/temp/*`
2. Agent invokes Harness prompt component with:
   > *“⚠️ WARNING: This command deletes files permanently. Command: `rm -rf /var/log/temp/*` on server 192.168.1.100. Continue? (Yes/No/Others)”*
3. User selects **Yes** (or types a modified command).
4. Agent proceeds only if explicitly confirmed.

---

## Error Handling
- If the user rejects (selects **No**), the agent **must not** call the API and should inform the user that the action was cancelled.
- If the API returns an error (e.g., connection failure), the agent should relay the error to the user and suggest troubleshooting steps (but **not** retry automatically without re‑confirmation).

---

## Security Notes
- The API is assumed to be deployed within a trusted network and may lack authentication – the agent does not manage credentials.
- Commands are executed with the SSH user’s privileges; the agent should never attempt to escalate privileges (e.g., sudo) unless the command explicitly includes it (and the user is warned accordingly).
- The agent should **not** cache or reuse user approval; every distinct command must be separately confirmed.

---

*This skill is designed for controlled, human‑supervised automation. Always prioritize safety and transparency.*
