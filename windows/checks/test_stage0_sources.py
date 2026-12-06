"""Static checks of the Windows stage 0 sources.

These checks run on any system. They confirm what the source text does and
does not contain. They do NOT prove that the tools compile or behave
correctly on Windows.

Run from the repository root:

    python3 -B -m unittest discover -s windows/checks -v
"""

import re
import unittest
from pathlib import Path


WINDOWS = Path(__file__).resolve().parents[1]
SRC = WINDOWS / "src"
PROBE_SOURCES = ("Native.cs", "Common.cs", "ClipboardProbe.cs")
ALL_SOURCES = PROBE_SOURCES + ("SyntheticOwner.cs", "ClipboardBlocker.cs")
CANARY = "CPB-STAGE0-CANARY"


def read(name):
    return (SRC / name).read_text(encoding="utf-8")


def strip_comments_and_strings(source):
    source = re.sub(r"///?[^\n]*", "", source)
    return re.sub(r'"(?:[^"\\\n]|\\.)*"', '""', source)


class Stage0SourceTests(unittest.TestCase):
    def test_expected_files_exist_and_are_the_only_sources(self):
        self.assertEqual(
            sorted(path.name for path in SRC.iterdir()), sorted(ALL_SOURCES)
        )

    def test_native_entry_points_are_a_closed_list(self):
        native = read("Native.cs")
        declared = set(re.findall(r"public static extern [\w.]+ (\w+)\(", native))
        self.assertEqual(
            declared,
            {
                "AddClipboardFormatListener",
                "RemoveClipboardFormatListener",
                "GetClipboardSequenceNumber",
                "IsClipboardFormatAvailable",
                "OpenClipboard",
                "CloseClipboard",
                "EmptyClipboard",
                "GetClipboardData",
                "SetClipboardData",
                "GetClipboardOwner",
                "RegisterClipboardFormat",
                "GlobalAlloc",
                "GlobalFree",
                "GlobalLock",
                "GlobalUnlock",
                "GlobalSize",
                "GetCurrentProcessId",
                "ProcessIdToSessionId",
                "WTSRegisterSessionNotification",
                "WTSUnRegisterSessionNotification",
            },
        )
        for name in ALL_SOURCES:
            if name != "Native.cs":
                self.assertNotIn("DllImport", read(name), name)

    def test_no_source_identifies_programs_or_uses_network_or_registry(self):
        forbidden = (
            "GetWindowText",
            "GetWindowThreadProcessId",
            "GetForegroundWindow",
            "EnumClipboardFormats",
            "GetClipboardFormatName",
            "CountClipboardFormats",
            "GetUpdatedClipboardFormats",
            "System.Net",
            "System.Diagnostics.Process",
            "Process.",
            "Registry",
            "Environment.UserName",
            "MachineName",
            "Clipboard.GetText",
            "Clipboard.GetData",
            "DateTime",
            "File.",
            "http",
        )
        for name in ALL_SOURCES:
            source = read(name)
            for token in forbidden:
                self.assertNotIn(token, source, f"{token} in {name}")

    def test_probe_requests_only_privacy_flags_and_synthetic_format(self):
        probe = strip_comments_and_strings(read("ClipboardProbe.cs"))
        requested = re.findall(r"GetClipboardData\(([^)]*)\)", probe)
        self.assertEqual(sorted(requested), ["format", "formatSynthetic"])
        callers = re.findall(r"ReadPrivacyFlag\(([^)]*)\)", probe)
        self.assertEqual(
            sorted(callers), ["formatCloud", "formatHistory", "uint format"]
        )
        text_uses = re.findall(r"[^\n]*CF_UNICODETEXT[^\n]*", probe)
        self.assertEqual(len(text_uses), 1)
        self.assertIn("IsClipboardFormatAvailable(Native.CF_UNICODETEXT)", text_uses[0])

    def test_probe_never_writes_or_owns_the_clipboard(self):
        probe = strip_comments_and_strings(read("ClipboardProbe.cs"))
        for token in ("SetClipboardData", "EmptyClipboard", "GetClipboardOwner",
                      "GlobalAlloc", "Marshal.Copy", "PtrToString"):
            self.assertNotIn(token, probe)
        self.assertEqual(probe.count("Marshal.ReadInt32"), 1)

    def test_probe_does_not_touch_the_clipboard_while_locked(self):
        probe = read("ClipboardProbe.cs")
        handler = probe[probe.index("private void OnClipboardUpdate()"):
                        probe.index("private static string Presence(")]
        gate = handler.index("if (locked)")
        returned = handler.index("return;", gate)
        for token in ("IsClipboardFormatAvailable", "OpenClipboard", "GetClipboardData",
                      "Presence(", "ReadPrivacyFlag(", "RequestSyntheticFormat("):
            position = handler.find(token)
            self.assertTrue(position == -1 or position > returned, token)

    def test_blocker_only_opens_and_closes(self):
        blocker = strip_comments_and_strings(read("ClipboardBlocker.cs"))
        self.assertEqual(
            set(re.findall(r"Native\.(\w+)", blocker)),
            {"OpenClipboard", "CloseClipboard"},
        )

    def test_owner_never_reads_clipboard_data(self):
        owner = strip_comments_and_strings(read("SyntheticOwner.cs"))
        for token in ("GetClipboardData", "GlobalSize", "Marshal.Read", "PtrToString"):
            self.assertNotIn(token, owner)

    def test_canary_text_exists_only_in_the_synthetic_owner(self):
        for name in ALL_SOURCES:
            count = read(name).count(CANARY)
            self.assertEqual(count, 1 if name == "SyntheticOwner.cs" else 0, name)

    def test_log_files_are_never_overwritten(self):
        common = read("Common.cs")
        self.assertIn("FileMode.CreateNew", common)
        for mode in ("FileMode.Create,", "FileMode.Append", "FileMode.OpenOrCreate",
                     "FileMode.Truncate"):
            self.assertNotIn(mode, common)

    def test_sources_avoid_syntax_newer_than_the_built_in_compiler(self):
        for name in ALL_SOURCES:
            code = strip_comments_and_strings(read(name))
            for token in ("=>", "?.", "nameof(", "out var", "out _", " is not ",
                          "switch {", "record ", "??="):
                self.assertNotIn(token, code, f"{token} in {name}")
            self.assertNotIn('$"', read(name), name)
            for opening, closing in ("{}", "()", "[]"):
                self.assertEqual(code.count(opening), code.count(closing), name)

    def test_each_tool_has_exactly_one_entry_point(self):
        for name in ("ClipboardProbe.cs", "SyntheticOwner.cs", "ClipboardBlocker.cs"):
            self.assertEqual(read(name).count("static int Main(string[] args)"), 1)
        for name in ("Native.cs", "Common.cs"):
            self.assertNotIn(" Main(", read(name))

    def test_build_script_uses_only_the_built_in_compiler_and_all_sources(self):
        script = (WINDOWS / "build.cmd").read_text(encoding="utf-8")
        for name in ALL_SOURCES:
            self.assertIn("%SRC%\\" + name, script)
        lowered = script.lower()
        for token in ("curl", "powershell", "invoke-webrequest", "http", "nuget",
                      "dotnet ", "runas", "reg add", "schtasks"):
            self.assertNotIn(token, lowered)
        self.assertEqual(script.count("/out:"), 3)

    def test_documents_exist(self):
        for name in ("README.md", "TEST-PROTOCOL.md"):
            self.assertTrue((WINDOWS / name).is_file(), name)

    def test_unique_canary_option_and_generation(self):
        owner = read("SyntheticOwner.cs")
        self.assertIn("--unique-canary", owner)
        self.assertIn("MakeCanaryId", owner)
        self.assertIn("Guid.NewGuid()", owner)
        self.assertIn("Substring(0, 16)", owner)
        self.assertIn("ToUpperInvariant()", owner)
        self.assertIn('CanaryBase + "-"', owner)
        self.assertEqual(owner.count(CANARY), 1)

    def test_unique_canary_id_is_emitted_by_owner_only(self):
        owner = read("SyntheticOwner.cs")
        self.assertIn('log.Write("canary_id"', owner)
        self.assertIn("text_published=", owner)
        probe = read("ClipboardProbe.cs")
        self.assertNotIn("canary_id", probe)
        self.assertNotIn(CANARY, probe)
        self.assertNotIn("unique-canary", probe)

    def test_unique_canary_preserves_default_behaviour(self):
        owner = read("SyntheticOwner.cs")
        self.assertIn("plan.CanaryId != null ? plan.CanaryId : CanaryText", owner)

    def test_owner_reads_open_error_right_after_the_failed_call(self):
        owner = strip_comments_and_strings(read("SyntheticOwner.cs"))
        body = owner[owner.index("private bool Open("):owner.index("private byte[] TextBytes(")]
        call = body.index("Native.OpenClipboard(windowHandle)")
        error = body.index("Marshal.GetLastWin32Error()")
        sleep = body.index("Thread.Sleep(OpenDelayMs)")
        self.assertLess(call, error)
        self.assertLess(error, sleep)
        # Nothing but the success branch may run between the call and the read.
        between = body[call:error]
        self.assertNotIn("Native.", between.replace("Native.OpenClipboard(windowHandle)", ""))
        self.assertNotIn("Thread.", between)
        self.assertEqual(body.count("Marshal.GetLastWin32Error()"), 1)
        self.assertIn("Stopwatch.StartNew()", body)
        self.assertIn("attempts++", body)

    def test_owner_publish_failure_line_keeps_old_fields_first(self):
        owner = read("SyntheticOwner.cs")
        self.assertIn(
            '" open=failed text_published=false" +\n'
            '                    " open_error=" + Fmt.Number(openError) +\n'
            '                    " open_attempts=" + Fmt.Number(openAttempts) +\n'
            '                    " open_time=" + Fmt.Bucket(openTime));',
            owner,
        )
        self.assertIn('details.Append(" open=ok");', owner)
        self.assertIn('" hold_after_error="', owner)
        self.assertIn('log.Write("owner_stop", "");', owner)

    def test_owner_returns_nonzero_when_a_publish_fails(self):
        owner = strip_comments_and_strings(read("SyntheticOwner.cs"))
        self.assertIn("private const int ExitPublishFailed = 3;", owner)
        self.assertIn("if (!window.Publish(index))", owner)
        self.assertIn("failedPublishes++;", owner)
        self.assertIn("return failedPublishes > 0 ? ExitPublishFailed : 0;", owner)
        raw = read("SyntheticOwner.cs")
        tail = raw[raw.index('log.Write("owner_stop", "");'):]
        self.assertNotIn("return 0;", tail)
        self.assertNotIn("window.Publish(index);", owner)


def method_body(source, start, end):
    return source[source.index(start):source.index(end)]


def protocol_section(heading, next_heading):
    text = (WINDOWS / "TEST-PROTOCOL.md").read_text(encoding="utf-8")
    return text[text.index(heading):text.index(next_heading)]


def declared_options(source):
    """Option names a tool accepts, taken from its Options.Parse call."""
    call = source[source.index("Options.Parse("):]
    call = call[:call.index("out error")]
    return set(re.findall(r'"(--[a-z-]+)"', call))


class Stage0DelayedRenderingTests(unittest.TestCase):
    """Checks added with the S8 rework: exact wait times and numbered requests."""

    def test_probe_logs_wait_start_and_measures_the_call_in_milliseconds(self):
        probe = read("ClipboardProbe.cs")
        body = method_body(probe, "private string RequestSyntheticFormat(",
                           "private void OnSessionChange(")
        order = [
            '"render_wait_start"',
            "Stopwatch.StartNew()",
            "Native.GetClipboardData(formatSynthetic)",
            "clock.Stop()",
            "waitMs = clock.ElapsedMilliseconds;",
        ]
        positions = [body.index(token) for token in order]
        self.assertEqual(positions, sorted(positions))
        # The handle is still never locked or read.
        for token in ("GlobalLock", "GlobalSize", "Marshal.Read"):
            self.assertNotIn(token, body)

    def test_probe_appends_render_wait_ms_after_the_old_fields(self):
        probe = read("ClipboardProbe.cs")
        body = method_body(probe, "private void HandleClipboardUpdate()",
                           "private static string Presence(")
        seq_after = body.index('details.Append(" seq_after=");')
        wait = body.index('details.Append(" render_wait_ms=")')
        written = body.index('log.Write("clipboard_update", details.ToString());',
                             wait)
        self.assertLess(seq_after, wait)
        self.assertLess(wait, written)
        self.assertIn('renderWaitMs < 0 ? "-" : Fmt.Number(renderWaitMs)', body)

    def test_probe_summary_keeps_old_fields_first(self):
        probe = read("ClipboardProbe.cs")
        body = method_body(probe, "public void Stop()",
                           "protected override void OnHandleCreated(")
        fields = re.findall(r'"\s?(\w+)="', body)
        self.assertEqual(fields, [
            "clipboard_updates", "gated_updates", "failed_opens",
            "other_session_events_ignored", "render_requests", "reentries",
        ])

    def test_probe_reentry_wrapper_only_counts_and_logs(self):
        probe = strip_comments_and_strings(read("ClipboardProbe.cs"))
        wrapper = method_body(probe, "private void OnClipboardUpdate()",
                              "private void HandleClipboardUpdate()")
        self.assertNotIn("Native.", wrapper)
        self.assertEqual(wrapper.count("HandleClipboardUpdate();"), 1)
        self.assertIn("handlerDepth--;", wrapper)
        self.assertIn("finally", wrapper)

    def test_owner_numbers_and_times_every_render_request(self):
        owner = read("SyntheticOwner.cs")
        body = method_body(owner, "private void OnRenderFormat(",
                           "private bool Open(")
        increment = body.index("renderRequests++;")
        request_line = body.index('log.Write("render_request"')
        sleep = body.index("Thread.Sleep(delay);")
        result_line = body.index('log.Write("render_result"')
        self.assertLess(increment, request_line)
        self.assertLess(request_line, sleep)
        self.assertLess(sleep, result_line)
        self.assertEqual(body.count('log.Write("render_result"'), 1)
        self.assertIn('" render_ms=" + Fmt.Number(clock.ElapsedMilliseconds)', body)

    def test_owner_start_describes_the_delayed_rendering_plan(self):
        owner = read("SyntheticOwner.cs")
        for token in ('" delay_text_ms="', '" delay_synthetic_ms="',
                      '" render_nothing="', '" stay_seconds="'):
            self.assertIn(token, owner)

    def test_owner_cleanup_and_summary_lines(self):
        owner = read("SyntheticOwner.cs")
        self.assertIn('"emptied_own_data=" + Fmt.Flag(emptied) +\n'
                      '                " still_owner=true" +\n'
                      '                " open=" + (opened ? "ok" : "failed")', owner)
        self.assertIn('"emptied_own_data=false still_owner=false"', owner)
        summary = owner.index('log.Write("owner_summary"')
        self.assertLess(summary, owner.index('log.Write("owner_stop", "");'))

    def test_owner_cleanup_runs_before_the_window_is_destroyed(self):
        # S8 (06.12.2026): during window destruction Windows no longer reports
        # the window as the owner, so the cleanup must run in Stop().
        owner = strip_comments_and_strings(read("SyntheticOwner.cs"))
        stop = method_body(owner, "public void Stop()", "private void ReleaseOwnData()")
        release = stop.index("ReleaseOwnData();")
        self.assertLess(release, stop.index("Application.ExitThread();"))
        self.assertIn("if (plan.Delayed)", stop)
        self.assertNotIn("OnHandleDestroyed", owner)
        cleanup = method_body(owner, "private void ReleaseOwnData()",
                              "protected override void OnHandleCreated(")
        self.assertEqual(cleanup.count("Native.EmptyClipboard()"), 1)
        self.assertLess(cleanup.index("Native.GetClipboardOwner() == windowHandle"),
                        cleanup.index("Native.EmptyClipboard()"))
        self.assertIn('" owner_version=0.2"', read("SyntheticOwner.cs"))

    def test_s8_uses_only_options_the_tools_accept(self):
        section = protocol_section("### S8.", "### S9.")
        owner_options = declared_options(read("SyntheticOwner.cs"))
        probe_options = declared_options(read("ClipboardProbe.cs"))
        owner_lines = re.findall(r"\.\\CpbSyntheticOwner\.exe[^\n]*", section)
        probe_lines = re.findall(r"\.\\CpbClipboardProbe\.exe[^\n]*", section)
        self.assertTrue(owner_lines)
        self.assertTrue(probe_lines)
        for line in owner_lines:
            self.assertTrue(set(re.findall(r"--[a-z-]+", line)) <= owner_options, line)
            self.assertIn("--stay-seconds", line)
            self.assertIn("--log", line)
            self.assertIn('"EXIT=$LASTEXITCODE"', line)
        for line in probe_lines:
            self.assertTrue(set(re.findall(r"--[a-z-]+", line)) <= probe_options, line)
        table = section[section.index("| Nr | `$proba` |"):]
        table = table[:table.index("\n\n")]
        rows = [row for row in table.splitlines() if re.match(r"\| [1-7] \| `", row)]
        self.assertEqual(len(rows), 7)
        for row in rows:
            options = set(re.findall(r"--[a-z-]+", row.split("|")[4]))
            self.assertTrue(options, row)
            self.assertTrue(options <= owner_options, row)
            self.assertIn("--stay-seconds", options, row)
        self.assertNotIn("--unique-canary", section.replace(
            "bez `--unique-canary`", ""))

    def test_s8_names_only_fields_the_tools_write(self):
        section = protocol_section("### S8.", "### S9.")
        sources = read("ClipboardProbe.cs") + read("SyntheticOwner.cs")
        for token in ("render_wait_start", "render_wait_ms", "probe_reentry",
                      "reentries", "render_requests", "owner_summary", "render_ms",
                      "render_request", "render_result", "clipboard_emptied",
                      "render_all_request", "emptied_own_data", "delay_synthetic_ms",
                      "delay_text_ms", "render_nothing", "stay_seconds",
                      "owner_waiting", "synthetic_render", "listener_removed",
                      "still_owner", "owner_version"):
            self.assertIn(token, section, token)
            self.assertIn(token, sources, token)
        self.assertIn("probe_version=0.2` lub nowszą", section)
        version = re.search(r'"probe_version=(\d+)\.(\d+)"', read("ClipboardProbe.cs"))
        self.assertIsNotNone(version)
        self.assertGreaterEqual((int(version.group(1)), int(version.group(2))), (0, 2))

    def test_probe_closes_its_log_when_the_session_ends(self):
        # S9 (06.12.2026): on sign-out the process ended after WM_ENDSESSION,
        # before Main wrote probe_stop.
        probe = strip_comments_and_strings(read("ClipboardProbe.cs"))
        handler = probe[probe.index("case Native.WM_ENDSESSION:"):]
        handler = handler[:handler.index("break;")]
        self.assertIn("if (m.WParam != IntPtr.Zero)", handler)
        self.assertIn("OnSessionEnding();", handler)
        ending = method_body(read("ClipboardProbe.cs"), "private void OnSessionEnding()",
                             "private void WriteSummary()")
        self.assertLess(ending.index("WriteSummary();"),
                        ending.index('log.Write("probe_stop", "reason=end_session");'))
        self.assertIn("stopLogged = true;", ending)
        self.assertNotIn("Native.", ending)
        main = probe[probe.index("static int Main("):]
        self.assertIn("if (!stopAlreadyLogged)", main)
        raw = read("ClipboardProbe.cs")
        self.assertEqual(raw.count('log.Write("probe_stop"'), 2)
        self.assertEqual(raw.count('"probe_summary"'), 1)
        self.assertIn('"probe_version=0.3"', raw)


if __name__ == "__main__":
    unittest.main()
