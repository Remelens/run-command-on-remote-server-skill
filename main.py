from flask import Flask, request, jsonify
import paramiko
import logging
import json
import os
import threading
import time

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# Configuration file path
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.json')

# Global variables
config = None
ssh_client = None
ssh_lock = threading.Lock()          # Ensures only one command runs at a time

def load_config():
    """Load the configuration file"""
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Failed to load configuration file: {e}")
        return None

def create_ssh_client():
    """Create a new SSH connection based on the configuration"""
    if config is None:
        raise RuntimeError("Configuration not loaded")
    host = config.get('host')
    username = config.get('username')
    password = config.get('password')
    port = config.get('port', 22)
    private_key_path = config.get('private_key')

    if not host or not username:
        raise ValueError("Configuration missing host or username")
    if not password and not private_key_path:
        raise ValueError("Configuration missing password or private_key")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    connect_kwargs = {
        'hostname': host,
        'port': port,
        'username': username,
        'timeout': 10
    }
    if private_key_path:
        key = paramiko.RSAKey.from_private_key_file(private_key_path)
        connect_kwargs['pkey'] = key
    else:
        connect_kwargs['password'] = password

    client.connect(**connect_kwargs)
    # Optional: enable keepalive (send a null packet every 30 seconds)
    transport = client.get_transport()
    if transport:
        transport.set_keepalive(30)
    logging.info(f"SSH connected successfully to {host}:{port}")
    return client

def get_ssh_client():
    """Get the current available SSH client, auto‑reconnect if disconnected"""
    global ssh_client
    with ssh_lock:
        if ssh_client is None:
            ssh_client = create_ssh_client()
        else:
            transport = ssh_client.get_transport()
            if transport is None or not transport.is_active():
                logging.warning("SSH connection lost, attempting to reconnect...")
                ssh_client.close()
                ssh_client = create_ssh_client()
        return ssh_client

@app.route('/execute', methods=['POST'])
def execute_command():
    """
    Execute a remote command
    Request JSON: {"command": "your command"}
    """
    global ssh_client
    if config is None:
        return jsonify({"error": "Server configuration not loaded, please check config.json"}), 500

    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    command = data.get('command')
    if not command:
        return jsonify({"error": "Missing command parameter"}), 400

    try:
        # Get connection (will auto‑reconnect)
        client = get_ssh_client()
        # Lock to avoid concurrency issues when multiple requests share the same connection
        with ssh_lock:
            stdin, stdout, stderr = client.exec_command(command, timeout=30)
            stdout_text = stdout.read().decode('utf-8', errors='ignore')
            stderr_text = stderr.read().decode('utf-8', errors='ignore')
            exit_status = stdout.channel.recv_exit_status()

        return jsonify({
            "success": True,
            "host": config.get('host'),
            "command": command,
            "stdout": stdout_text,
            "stderr": stderr_text,
            "exit_status": exit_status
        })

    except Exception as e:
        logging.error(f"Command execution failed: {e}")
        # On error, mark the connection as None so it will be recreated on the next request
        with ssh_lock:
            if ssh_client:
                ssh_client.close()
                ssh_client = None
        return jsonify({"error": f"Execution failed: {str(e)}"}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    # Initialize configuration
    config = load_config()
    if config is None:
        logging.critical("Configuration file missing or malformed, service will not be able to execute commands")
    else:
        # Attempt to establish the initial SSH connection
        try:
            ssh_client = create_ssh_client()
            logging.info("Initial SSH connection established successfully")
        except Exception as e:
            logging.error(f"Initial SSH connection failed: {e}")
            ssh_client = None
    # Start the Flask service
    app.run(host='0.0.0.0', port=5000, debug=True)
