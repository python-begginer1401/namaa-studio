#!/bin/bash
set -eu
mkdir -p dist/vendor
cp public/{index.html,studio.css,studio.js,config.js,lesson.mp4,lesson.srt,lesson.vtt} dist/
test -s dist/lesson.mp4
npm install --prefix build --ignore-scripts --no-audit --no-fund --omit=optional pdfjs-dist@6.5.438 fflate@0.8.4
cp build/node_modules/pdfjs-dist/build/pdf{,.worker}.min.mjs dist/vendor/
cp build/node_modules/fflate/umd/index.js dist/vendor/fflate.js
cp build/node_modules/pdfjs-dist/LICENSE dist/vendor/pdf-license.txt
cp build/node_modules/fflate/LICENSE dist/vendor/fflate-license.txt
