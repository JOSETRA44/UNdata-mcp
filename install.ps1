# One-command install for Windows (PowerShell).
# Installs both the `undata` CLI and the `undata-mcp` server onto your PATH.
#
#   ./install.ps1              # base install
#   ./install.ps1 -Export      # include Parquet export support

param(
    [switch]$Export
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Error "uv is not installed. Get it from https://docs.astral.sh/uv/ then re-run."
}

$target = if ($Export) { "$here[export]" } else { $here }

Write-Host "Installing undata (CLI + MCP) from $here ..." -ForegroundColor Cyan
uv tool install --force $target

Write-Host ""
Write-Host "Done. Try:" -ForegroundColor Green
Write-Host "  undata --help"
Write-Host "  undata dataflows"
Write-Host "  undata-mcp        # start the MCP server on stdio"
