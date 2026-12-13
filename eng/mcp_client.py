"""Small developer stdio client for isolated package checks and live agent trials."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


class Client:
    def __init__(self, process):
        self.process = process
        self.sequence = 0

    def request(self, method, params, notify=False):
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            self.sequence += 1
            message["id"] = self.sequence
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        if not notify:
            reply = json.loads(self.process.stdout.readline())
            if reply["jsonrpc"] != "2.0" or reply["id"] != self.sequence or "error" in reply:
                raise RuntimeError(reply)
            return reply["result"]

    def call(self, name, **arguments):
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        text = result["content"][0]["text"]
        if result["isError"]:
            raise ValueError(text)
        return json.loads(text)


def smoke(client, root):
    path = str(root / "trial.html")
    target = dict(path=path, projectId="trial")
    client.call("vw_create", **target, title="Garden", purpose="Grow herbs")
    draft = client.call("vw_propose", **target, intent="Plan watering",
                        edits=[dict(action="add", id="water", text="Water Mondays", parent="purpose")])["draft"]
    page = client.call("vw_preview", draft=draft, reviewed=True)
    key = page.pop("reviewerKey")
    if page != client.call("vw_evidence", path=path, key=key):
        raise RuntimeError("Review page mismatch")
    try:
        client.call("vw_save", draft=draft)
    except ValueError as error:
        if "agentReviewBlocked" not in str(error):
            raise
    else:
        raise RuntimeError("Unreviewed save allowed")
    # Synthetic decision for offline checks only.
    result = client.call("vw_save", draft=draft, decision=dict(decision="allow", summary="Offline fixture", concerns=[]))
    if (result["status"] != "written" or list(root.iterdir()) != [Path(path)]
            or client.call("vw_read", **target, query="node", value="water")["text"] != "Water Mondays"):
        raise RuntimeError("MCP publication mismatch")
    print("Isolated MCP smoke passed")


def run(launcher, root, automated):
    command = [sys.executable, "-I", "-S", "-B", str(launcher), "mcp", "--root", str(root)]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          encoding="utf-8", cwd=root) as process:
        client = Client(process)
        hello = client.request("initialize", dict(protocolVersion="2025-11-25", capabilities={},
                                                  clientInfo=dict(name="vw-check", version="1")))
        client.request("notifications/initialized", {}, notify=True)
        tools = {t["name"]: t for t in client.request("tools/list", {})["tools"]}
        if automated:
            smoke(client, root)
        else:
            print(hello["instructions"], *tools, sep="\n", flush=True)
            for line in sys.stdin:
                field, _, body = line.strip().partition(" ")
                if field == "exit":
                    break
                try:
                    result = tools[body] if field == "help" else client.call(field, **json.loads(body))
                    print(json.dumps(result, separators=(",", ":")), flush=True)
                except (KeyError, TypeError, ValueError) as error:
                    print("Error", error, flush=True)
        process.stdin.close()
        if process.wait(timeout=10):
            raise RuntimeError("MCP server exited unsuccessfully")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("launcher", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--trial", type=Path, help="Existing empty disposable project folder")
    args = parser.parse_args()
    if args.smoke:
        with tempfile.TemporaryDirectory(prefix="vw-mcp-test-") as folder:
            run(args.launcher.resolve(), Path(folder).resolve(), True)
    else:
        if any(args.trial.iterdir()):
            parser.error("Use an empty trial directory")
        run(args.launcher.resolve(), args.trial.resolve(), False)
