import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from validated_world import __version__
from validated_world.mcp import Tools, serve
from validated_world.scratch import scratch_path


ALLOW = dict(decision="allow", summary="Offline test", concerns=[])


class McpTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.path = self.root / "flower bed.html"
        self.target = dict(path=str(self.path), projectId="herbs")
        self.tools = Tools(self.root)
        self.addCleanup(self.tools.close)
        self.call = self.tools.call
        self.create = dict(**self.target, title="Herbs", purpose="Grow basil 🌿")
        self.edits = [dict(action="add", id="budget", parent="purpose", text="One hour", tags=["water"]),
                      dict(action="add", id="plan", parent="purpose", text="Water Mondays"),
                      dict(action="add", id="affects", entity="edge", source="budget", target="plan",
                           relationship="constrains", reviewDirection="sourceToTarget",
                           rationale="The budget limits the schedule.")]

    def propose(self, **kwargs):
        self.call("vw_create", self.create)
        return self.call("vw_propose", dict(**self.target, intent="Limit water", edits=self.edits, **kwargs))

    def test_stdio_lifecycle_recovery_strict_input_and_eof(self):
        def rpc(method, params=None, rid=1):
            data = dict(jsonrpc="2.0", method=method, params=params or {})
            if rid is not None:
                data["id"] = rid
            return json.dumps(data)
        hello = rpc("initialize", dict(protocolVersion="unsupported", capabilities={},
                                       clientInfo=dict(name="dev", version="1")), "a")
        def tool(name, **args):
            return rpc("tools/call", dict(name=name, arguments=args))
        messages = ["{", "[]", '{"id":2,"id":3}', rpc("initialize"), rpc("ping"), hello, hello,
                    rpc("tools/list"), rpc("notifications/initialized", rid=None), rpc("tools/list"),
                    rpc("other"), rpc("tools/list", {"cursor": "x"}), tool("change.write"),
                    tool("vw_create", **self.create), tool("vw_inspect", path=str(self.path)),
                    tool("vw_propose", **self.target, edits=self.edits, intent="Test", skipDependencies=True),
                    tool("vw_propose", **self.target, edits=self.edits, intent="Test")]
        out = io.BytesIO()
        serve(io.BytesIO("\n".join(messages).encode()), out, self.root)
        rows = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual(len(rows), len(messages) - 1)
        self.assertEqual([r.get("error", {}).get("code") for r in rows[:12]],
                         [-32700, -32600, -32700, -32602, None, None, -32600, -32002, None, -32601, -32602, -32602])
        self.assertEqual(rows[5]["id"], "a")
        self.assertEqual(rows[5]["result"]["protocolVersion"], "2025-11-25")
        tools = rows[8]["result"]["tools"]
        self.assertTrue(all(t["inputSchema"]["additionalProperties"] is False for t in tools))
        self.assertNotIn("change.write", [t["name"] for t in tools])
        self.assertEqual([r["result"]["isError"] for r in rows[-4:]], [False, False, True, False])
        self.assertEqual(list(self.root.iterdir()), [self.path])
        self.assertEqual(self.call("vw_inspect", {"path": str(self.path)})["nodeCount"], 1)

    def test_complete_pages_cross_connection_and_revision_bound_block(self):
        result = self.propose(limit=2)
        old = result["draft"]
        review = dict(draft=old, reviewed=True)
        with self.assertRaisesRegex(ValueError, "every"):
            self.call("vw_preview", review)
        while result["page"]["nextCursor"]:
            result = self.call("vw_affected", dict(draft=old, cursor=result["page"]["nextCursor"], limit=2))
        first = self.call("vw_preview", dict(**review, limit=1))
        self.assertIn("Continue vw_preview", first["nextAction"])
        with self.assertRaisesRegex(ValueError, "complete"):
            self.call("vw_save", dict(draft=old, decision=ALLOW))
        key = first.pop("reviewerKey")
        other = Tools(self.root)
        self.addCleanup(other.close)
        self.assertEqual(other.call("vw_evidence", dict(path=str(self.path), key=key)), first)
        with self.assertRaises(ValueError):
            other.call("vw_evidence", dict(path=str(self.path), key=key + "1"))
        with self.assertRaisesRegex(ValueError, "stale"):
            other.call("vw_save", dict(draft=old, decision=ALLOW))
        full = self.call("vw_preview", review)
        self.assertIn("fresh reviewer", full["nextAction"])
        self.assertIsNone(full["reviewPage"]["nextCursor"])
        self.assertTrue(full["reviewPage"]["allEvidencePresented"])
        self.assertEqual(self.call("vw_save", dict(draft=old))["status"], "agentReviewBlocked")
        block = dict(decision="block", summary="Revise",
                     concerns=[dict(code="time", message="Unclear units", citations=[{"entityId": "budget"}])])
        self.assertEqual(self.call("vw_save", dict(draft=old, decision=block))["status"], "agentReviewBlocked")
        with self.assertRaisesRegex(ValueError, "already recorded"):
            self.call("vw_save", dict(draft=old, decision=ALLOW))
        revision = self.call("vw_patch", dict(draft=old, edits=[dict(action="replace", id="budget",
                                                                    text="One hour weekly")]))["draft"]
        with self.assertRaisesRegex(ValueError, "stale"):
            self.call("vw_save", dict(draft=old, decision=ALLOW))
        self.call("vw_preview", dict(draft=revision, reviewed=True, limit=100))
        self.assertEqual(self.call("vw_save", dict(draft=revision, decision=ALLOW))["status"], "written")
        self.assertFalse(scratch_path(self.path).exists())
        def read(query, **args):
            return self.call("vw_read", dict(**self.target, query=query, **args))
        self.assertEqual(read("node", value="budget")["tags"], ["water"])
        self.assertEqual(read("tag", value="water")["totalCount"], 1)
        self.assertEqual(read("dependencies", value="budget")["items"][0]["to"], "plan")
        self.assertTrue(read("context", value="plan")["contextNodes"])
        self.assertEqual(read("nodes")["totalCount"], 3)
        self.assertTrue(read("health"))
        with self.assertRaises(ValueError):
            read("search")
        with self.assertRaises(ValueError):
            read("edges", value="unused")

    def test_packets_require_synthesis_and_supplements_reset_approval(self):
        draft = self.propose()["draft"]
        def plan():
            return self.call("vw_preview", dict(draft=draft, reviewed=True, packets=True, limit=100))
        def packets(action, **kwargs):
            return self.call("vw_packets", dict(draft=draft, action=action, **kwargs))
        def allow(pid):
            page = packets("packet", packetId=pid, limit=200)
            return packets("result", binding=page["binding"],
                           result=dict(**ALLOW, citations=[{"entityId": "purpose"}], questions=[]))
        with self.assertRaisesRegex(ValueError, "vw_preview"):
            packets("plan")
        initial = plan()
        self.assertEqual(packets("plan")["planFingerprint"], initial["planFingerprint"])
        packets("context", entityIds=["purpose"])
        current = plan()
        self.assertNotEqual(initial["planFingerprint"], current["planFingerprint"])
        with self.assertRaises(ValueError):
            allow("synthesis")
        for pid in {i["packetId"] for i in current["items"]} - {"synthesis"}:
            self.assertFalse(allow(pid)["allAllowed"])
        with self.assertRaisesRegex(ValueError, "branch"):
            self.call("vw_save", dict(draft=draft, decision=ALLOW))
        self.assertEqual(self.call("vw_save", dict(draft=draft))["status"], "agentReviewBlocked")
        self.assertTrue(allow("synthesis")["allAllowed"])
        self.assertEqual(self.call("vw_save", dict(draft=draft))["status"], "written")

    def test_paths_identity_and_failed_begin_release_writer(self):
        self.call("vw_create", self.create)
        original = self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            self.call("vw_create", self.create)
        for path in ("here.html", self.root / "../escape.html", self.root.parent / "outside.html", self.root / "x.db"):
            with self.assertRaises(ValueError):
                self.call("vw_inspect", dict(path=str(path)))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.call("vw_read", dict(path=str(self.path), projectId="wrong", query="nodes"))
        fields = dict(**self.target, intent="Test", edits=self.edits)
        for bad in (dict(projectId="other"), dict(edits=[]), dict(limit=True), dict(edits="bad"),
                    dict(edits=[dict(action="remove", id="purpose", text="bad")]),
                    dict(edits=[dict(action="replace", id="purpose", parent="purpose")]),
                    dict(edits=[dict(action="replace")]), dict(edits=[None]), dict(edits=[dict(action="x", id="y")])):
            with self.assertRaises(ValueError):
                self.call("vw_propose", fields | bad)
            self.assertFalse(scratch_path(self.path).exists())
        draft = self.call("vw_propose", fields)["draft"]
        self.call("vw_patch", dict(draft=draft, edits=[dict(action="replace", entity="edge", id="affects",
                                                           rationale="Needed to plan")]))
        new = next(iter(self.tools.drafts))
        self.call("vw_discard", dict(draft=new))
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_patched_direct_claims_keep_their_dependency_in_fresh_review(self):
        original = self.propose()["draft"]
        self.call("vw_preview", dict(draft=original, reviewed=True))
        self.call("vw_save", dict(draft=original, decision=ALLOW))
        change = self.call("vw_propose", dict(**self.target, intent="Reduce the budget",
                           edits=[dict(action="replace", id="budget", text="30 minutes")]))
        self.assertIn(["affects"], [row["value"]["explanation"]["edges"] for row in change["items"]
                                    if row["kind"] == "affectedNode"])
        draft = self.call("vw_patch", dict(draft=change["draft"], edits=[
            dict(action="replace", id="plan", text="Water Mondays for 30 minutes")]))["draft"]
        preview = self.call("vw_preview", dict(draft=draft, reviewed=True))
        page = self.call("vw_evidence", dict(path=str(self.path), key=preview["reviewerKey"]))
        links = [row["supplementalEvidence"]["proposedEdge"] for row in page["reviewPage"]["items"]
                 if row["kind"] == "supplementalEvidence"]
        self.assertEqual([edge["id"] for edge in links], ["affects"])
        block = dict(decision="block", summary="Check timing", concerns=[
            dict(code="limits", message="Confirm budget", citations=[{"entityId": "affects"}])])
        self.assertEqual(self.call("vw_save", dict(draft=draft, decision=block))["status"], "agentReviewBlocked")

    def test_external_change_blocks_save_but_allows_discard(self):
        draft = self.propose()["draft"]
        self.call("vw_preview", dict(draft=draft, reviewed=True))
        other = self.path.read_bytes().replace(b"Grow basil", b"Grow mint")
        self.path.write_bytes(other)
        with self.assertRaisesRegex(ValueError, "stale-base"):
            self.call("vw_save", dict(draft=draft, decision=ALLOW))
        self.call("vw_discard", dict(draft=draft))
        self.assertEqual(self.path.read_bytes(), other)
        self.assertFalse(scratch_path(self.path).exists())

    def test_unpublished_preserved(self):
        draft = self.propose()["draft"]
        self.call("vw_preview", dict(draft=draft, reviewed=True, limit=100))
        before = self.path.read_bytes()
        with patch.object(self.tools.app.store.publisher, "publish", side_effect=OSError("offline")):
            result = self.call("vw_save", dict(draft=draft, decision=ALLOW))
        self.assertEqual(result["status"], "unpublished")
        self.tools.close()
        self.assertEqual(self.path.read_bytes(), before)
        recovery = Path(result["workingDbPath"])
        self.assertTrue(recovery.exists())
        self.tools.app.store.retry_export(recovery)
        self.assertFalse(recovery.exists())

    def test_portable_and_host_entries_use_bundled_python(self):
        def read(relative):
            return json.loads((ROOT / relative).read_text(encoding="utf-8"))
        config = read("mcp.json")
        self.assertEqual(config, read("packaging/plugin/mcp.json"))
        server = config["mcpServers"]["validated-world"]
        claude = read(".claude-plugin/plugin.json")
        self.assertEqual(claude["mcpServers"]["validated-world"], json.loads(
            json.dumps(server).replace("PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT")))
        self.assertEqual(read(".claude-plugin/marketplace.json"), read(".github/plugin/marketplace.json"))
        for manifest in (claude, read("plugin.json"), read("server.json"), read("server.json")["packages"][0]):
            self.assertEqual(manifest["version"], __version__)
        self.assertIn("mcp-name: " + read("server.json")["name"], (ROOT / "README.md").read_text(encoding="utf-8"))
        launch = [a.replace("${PLUGIN_ROOT}", str(ROOT)) for a in server["args"]]
        request = dict(id=1, jsonrpc="2.0", method="initialize", params=dict(
            protocolVersion="2025-06-18", clientInfo={"name":"tests","version":"1"}, capabilities={}))
        result = subprocess.run([sys.executable, *launch], input=json.dumps(request) + "\n", text=True,
                                check=True, capture_output=True, cwd=self.root, timeout=10)
        self.assertEqual(json.loads(result.stdout)["result"]["protocolVersion"], "2025-06-18")
