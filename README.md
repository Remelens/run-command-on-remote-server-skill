# run-command-on-remote-server

> Whoa! My server had got hacked!

> Directly using agents on server is unsafe for my api keys...

Why not enable your agents control your server locally? 
 
_Enable agents to execute shell commands on a remote server._

---

## Features

- **Persistent SSH connection** – Reused after establishment with automatic reconnection, reducing authentication overhead.
- **Thread‑safe** – Only one command executes at a time (enforced by a lock), suitable for automation tasks.
- **Flexible authentication** – Supports password or RSA private key (private key takes precedence).
- **Keep‑alive** – Sends a null packet every 30 seconds to prevent firewalls from dropping idle connections.
- **Error recovery** – Automatically reconnects on the next request if the connection is lost.
- **Health check** – Provides a `/health` endpoint for monitoring.

---

## Environment

- Python 3.6 or higher

---

## Installtion

### 1. Clone this repo

```bash
git clone https://github.com/Remelens/run-command-on-remote-server-skill.git
```

### 2. Install requirements

```bash
pip install -r requirements.txt
```

### 3. Configure agents

Copy the `run-command-on-remote-server` to your agent skills directory.

Opencode:

```bash
cp -r run-command-on-remote-server ~/.config/opencode/skills/
#or
cp -r run-command-on-remote-server .opencode/skills/
```

Claude Code:

```bash
cp -r run-command-on-remote-server ~/.config/claude/skills/
#or
cp -r run-command-on-remote-server .claude/skills/
```


### 4. Configure transmission server

Create `config.json` via:

```bash
cp config.json.def config.json
chmod 600 config.json
```

with default config using password login:

```json
{
    "host": "127.0.0.1",
    "port": 22,
    "username": "root",
    "password": "passwd",
    "private_key": null
}
```

with config using private key login:

```json
{
    "host": "127.0.0.1",
    "port": 22,
    "username": "root",
    "password": null,
    "private_key": "/home/user/.ssh/id_rsa"
}
```

> **Caution**：Make sure the permissions of `config.json` are set to `600` in order to avoid leaking sensitive information.

### 5. Run transmission server

```bash
python main.py
```
The default listening address is `0.0.0.0:5000`, which is able to modify at `app.run()`.

---

## API Docs

### Base URL
`http://<server-ip>:5000`

---

### 1. Running command

**Method**：`POST /execute`  
**Body**：`application/json`,includes the `command` field.

**Example**：
```bash
curl -X POST http://localhost:5000/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "df -h"}'
```

**Success**（HTTP 200）：
```json
{
  "success": true,
  "host": "192.168.1.100",
  "command": "df -h",
  "stdout": "Filesystem      Size  Used Avail Use% Mounted on\n/dev/sda1        50G   20G   28G  42% /\n",
  "stderr": "",
  "exit_status": 0
}
```

**Failed**（HTTP 400 or 500）：
```json
{
  "error": "infomation"
}
```


The following table lists common error responses from the `/execute` endpoint:

| Error Message | Cause |
|---------------|-------|
| `Request body must be JSON` | The request body is not a valid JSON object. |
| `Missing command parameter` | The `command` field is missing from the request body. |
| `Server configuration not loaded` | `config.json` is missing, malformed, or could not be read. |
| `Authentication failed, please check username/password/key` | The provided SSH credentials (password or private key) are invalid. |
| `SSH connection error` | The remote server is unreachable, or the SSH service is not responding. |
| `Command execution timeout` | The command ran for more than the allowed 30 seconds (timeout is configurable). |

### 2. Health check

**Method**：`GET /health`  
**Response**（HTTP 200）：
```json
{
  "status": "ok"
}
```

Used to verify the service is running and responsive.

---

## Caution

1. **Network isolation** – Do not expose the service to the public internet. It is recommended to access it via VPN or internal network. If exposure is unavoidable, use a reverse proxy (e.g., nginx) and add authentication (e.g., API Key).

2. **Credential protection** – `config.json` contains sensitive information. Make sure to set file permissions to `600` and never commit it to version control.

3. **Least privilege** – The SSH user should be granted only the minimum permissions required to execute necessary commands. Avoid using root.

4. **Command restrictions** – This service does not provide command whitelisting or filtering. The caller must control the security of commands themselves.

5. **Log monitoring** – The service logs connection and error information. It is recommended to review logs regularly.

---

## License

MIT License

---

## Contribute & Feedback

Please create Issue or Pull Request.

---

Copyright 2022-2026 Remelens