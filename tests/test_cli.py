import pytest

from bazel_compile_commands.cli import (
    _action_to_compile_command,
    _aquery_expression,
    _parse_args,
)


# Parametrized test for action to compile command for both Linux and MSVC:
@pytest.mark.parametrize(
    "action, expected",
    [
        # Linux/gcc
        (
            {
                "arguments": [
                    "gcc",
                    "-iquote",
                    "external/foo",
                    "-isystem",
                    "external/bar",
                    "-c",
                    "src/foo.cc",
                ]
            },
            {
                "directory": "/good/project",
                "arguments": [
                    "gcc",
                    "-iquote",
                    "bazel-project/external/foo",
                    "-isystem",
                    "bazel-project/external/bar",
                    "-c",
                    "src/foo.cc",
                ],
                "file": "src/foo.cc",
            },
        ),
        (
            # -c src.cc before arguments that should be patched.
            {
                "arguments": [
                    "clang++",
                    "-c",
                    "external/foo/src.cc",
                    "-isystem",
                    "external/bar",
                ]
            },
            {
                "directory": "/good/project",
                "arguments": [
                    "clang++",
                    "-c",
                    "bazel-project/external/foo/src.cc",
                    "-isystem",
                    "bazel-project/external/bar",
                ],
                "file": "bazel-project/external/foo/src.cc",
            },
        ),
        (
            # compiler in external/, --sysroot, and -B.
            {
                "arguments": [
                    "external/some/compiler",
                    "--sysroot=external/sysroot",
                    "-Bexternal/toolchain",
                    "--sysroot",
                    "external/split-sysroot",
                    "-B",
                    "external/split-toolchain",
                    "-c",
                    "src/foo.cc",
                ]
            },
            {
                "directory": "/good/project",
                "arguments": [
                    "bazel-project/external/some/compiler",
                    "--sysroot=bazel-project/external/sysroot",
                    "-Bbazel-project/external/toolchain",
                    "--sysroot",
                    "bazel-project/external/split-sysroot",
                    "-B",
                    "bazel-project/external/split-toolchain",
                    "-c",
                    "src/foo.cc",
                ],
                "file": "src/foo.cc",
            },
        ),
        # Windows/MSVC
        (
            {
                "arguments": [
                    "cl.exe",
                    "/Iexternal/foo",
                    "/external:Iexternal/bar",
                    "/c",
                    "src/foo.cc",
                ]
            },
            {
                "directory": "/good/project",
                "arguments": [
                    "cl.exe",
                    "/Ibazel-project/external/foo",
                    "/external:Ibazel-project/external/bar",
                    "/c",
                    "src/foo.cc",
                ],
                "file": "src/foo.cc",
            },
        ),
    ],
)
def test_action_to_compile_command(action, expected):
    result = _action_to_compile_command(
        "/good/project",
        "project",
        action,
    )
    assert result == expected


def test_parse_args_accepts_aquery_args_after_separator():
    args = _parse_args(["--", "--config=myconfig", "//foo"])
    assert args.aquery_args == ["--config=myconfig", "//foo"]


def test_parse_args_allows_no_aquery_args():
    args = _parse_args([])
    assert args.aquery_args == []
    assert args.targets is None


def test_parse_args_accepts_targets_before_aquery_args():
    args = _parse_args(["--targets", "//foo", "//bar", "--", "--config=myconfig"])
    assert args.targets == ["//foo", "//bar"]
    assert args.aquery_args == ["--config=myconfig"]


def test_aquery_expression_defaults_to_all_targets():
    assert _aquery_expression(None) == 'mnemonic("CppCompile", deps(...))'


def test_aquery_expression_uses_requested_targets():
    assert _aquery_expression(["//foo", "//bar"]) == (
        'mnemonic("CppCompile", deps(set(//foo //bar)))'
    )


def test_parse_args_requires_separator_for_aquery_args():
    with pytest.raises(SystemExit) as exc_info:
        _parse_args(["//foo"])

    assert exc_info.value.code == 2
