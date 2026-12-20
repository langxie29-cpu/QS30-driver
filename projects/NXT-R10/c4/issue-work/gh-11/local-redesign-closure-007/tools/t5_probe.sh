#!/bin/bash
set -e
cd /work
echo "=== PWD ==="; pwd
echo "=== cad tree ==="; ls -la cad/ 2>/dev/null || true
echo "=== cad/DRV ==="; ls -la cad/DRV/ 2>/dev/null || true
echo "=== pre tree ==="; ls -la pre/ 2>/dev/null || true
echo "=== pre/DRV ==="; ls -la pre/DRV/ 2>/dev/null || true
echo "=== tools ==="; ls -la tools/ 2>/dev/null || true
echo "=== rc6/tools ==="; ls -la rc6/tools/ 2>/dev/null || true
echo "=== evidence ==="; ls -la evidence/ 2>/dev/null || true
echo "=== evidence/T5 ==="; ls -la evidence/T5/ 2>/dev/null || true
echo "=== logs ==="; ls -la logs/ 2>/dev/null | tail -30 || true
echo "=== .regression ==="; cat .regression 2>/dev/null || true
echo "=== QUEUE ==="; cat QUEUE 2>/dev/null || true
echo "=== t0.json ==="; ls -la t0.json 2>/dev/null || true
echo "=== now.json ==="; ls -la now.json 2>/dev/null || true
echo "=== evidence/final ==="; ls -la evidence/final/ 2>/dev/null || true
