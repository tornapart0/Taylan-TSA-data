#!/bin/bash
set -eu
cd "$(dirname "$0")"
exec /opt/anaconda3/bin/python study.py
