#!/usr/bin/env python3
"""Inline protocol.js into index.html -> dist.html (single file, no server needed).
Run: python3 ble-web/build.py
"""
import re, pathlib
here = pathlib.Path(__file__).parent
html = (here / 'index.html').read_text()
proto = (here / 'protocol.js').read_text()
# strip ES module syntax -> plain script scope
proto = re.sub(r'^export\s+', '', proto, flags=re.M)
proto = proto.replace('async function deflate', 'async function deflate')
html = html.replace('<script type="module">', '<script type="module">\n/* --- protocol.js --- */\n' + proto + '\n/* --- app --- */')
# module import line is now redundant
html = re.sub(r"^import \{.*\} from './protocol\.js';\n", '', html, flags=re.M)
# module flag can stay (top-level await is not used)
(here / 'dist.html').write_text(html)
print('wrote', here / 'dist.html', len(html), 'bytes')
