// The agent venv's python: POSIX puts it in bin/, Windows in Scripts/.
export const AGENT_PYTHON =
  process.platform === "win32"
    ? "../../services/agent/.venv/Scripts/python.exe"
    : "../../services/agent/.venv/bin/python";
