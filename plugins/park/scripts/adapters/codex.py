"""Optional Codex App Server background-terminal API, without model turns."""
import json
from pathlib import Path
import time


class Client:
    def __init__(self, socket):
        try:
            from websockets.sync.client import unix_connect
        except ImportError:
            raise ValueError("Codex socket adapter needs optional Python websockets (tested: 16.0)") from None
        self.connection = unix_connect(str(socket), open_timeout=5, close_timeout=1,
                                       max_size=16 * 1024 * 1024, max_queue=1)
        self.sequence = 0
        try:
            self.call("initialize", {"clientInfo": {"name": "park", "version": "0.5.0"},
                                     "capabilities": {"experimentalApi": True}})
        except Exception:
            self.close()
            raise

    def call(self, method, params):
        self.sequence += 1
        self.connection.send(json.dumps({"id": self.sequence, "method": method, "params": params}))
        deadline = time.monotonic() + 5
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError("Codex RPC deadline exceeded")
            message = json.loads(self.connection.recv(timeout=left))
            if message.get("id") != self.sequence:
                continue
            if "error" in message:
                raise ValueError("Codex " + method + ": " + str(message["error"]))
            return message["result"]

    def close(self):
        self.connection.close()

    def terminals(self, thread):
        rows, seen, identifiers, cursor = [], set(), set(), None
        for _ in range(100):
            result = self.call("thread/backgroundTerminals/list",
                               {"threadId": thread, "limit": 100, "cursor": cursor})
            for row in result["data"]:
                if not all(isinstance(row.get(k), str) and row[k] for k in ("processId", "itemId", "cwd", "command")):
                    raise ValueError("invalid Codex terminal metadata")
                if not Path(row["cwd"]).is_absolute():
                    raise ValueError("Codex terminal cwd is not absolute")
                if row["processId"] in identifiers:
                    raise ValueError("duplicate Codex process handle")
                identifiers.add(row["processId"])
                rows.append(row)
            cursor = result.get("nextCursor")
            if cursor is None:
                return rows
            if cursor in seen:
                raise ValueError("Codex terminal pagination repeated a cursor")
            seen.add(cursor)
        raise ValueError("Codex terminal pagination exceeded 100 pages")

    def present(self, resource):
        rows = self.terminals(resource["thread"])
        for row in rows:
            if row["processId"] == resource["processId"]:
                if any(row[k] != resource[k] for k in ("itemId", "command", "cwd")):
                    raise ValueError("Codex process handle now identifies a different job")
                return True
        return False

    def stop(self, resource, timeout):
        # Never use the bulk clean endpoint: the plan names individual jobs.
        if not self.present(resource):
            return
        result = self.call("thread/backgroundTerminals/terminate",
                           {"threadId": resource["thread"], "processId": resource["processId"]})
        if result.get("terminated") is not True:
            raise ValueError("Codex did not confirm termination")
        deadline = time.monotonic() + timeout
        while self.present(resource):
            if time.monotonic() >= deadline:
                raise TimeoutError("Codex terminal exit was not confirmed")
            time.sleep(0.05)
