#!/bin/bash
# Copyright 2026 AzoraLabs
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

#
# Builds the reactive-ECS UI template.
#
# `check` type-checks the staged tree. `run` compiles it to a native executable
# and launches it - the window, Metal pipelines and text rasterisation are
# Objective-C calls, and `azora run` goes through the interpreter, which has no
# FFI. A GUI therefore has to be a native build; there is no interpreted path to
# a window.
#
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
ENGINE_DIR="${AZORA_ENGINE_SRC:-$APP_DIR/../..}"
AZORA="${AZORA_BIN:-$APP_DIR/../../../azora-lang/build/release/azora}"
exec bash "$ENGINE_DIR/tools/build.sh" "$APP_DIR" "${1:-check}" "$AZORA"
