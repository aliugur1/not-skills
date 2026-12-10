"""Build notebook: python3 build.py [c|java|verilog|python|plain] [out.pdf]
Joins head.html + p1.html, p2.html, ... + closing tags; highlights <pre class="kod" data-t="Title">raw code</pre>;
writes notlar.html and prints it to PDF with headless Chrome. Run inside the project folder."""
import glob
import html
import os
import re
import shutil
import subprocess
import sys

LANG = sys.argv[1] if len(sys.argv) > 1 else 'plain'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'Defter.pdf'
KWS = {
 'c': 'typedef|struct|int|char|void|float|double|return|if|else|for|while|do|switch|case|default|break|continue|NULL|sizeof|malloc|realloc|free|const|unsigned|long',
 'java': 'class|interface|enum|extends|implements|public|private|protected|static|final|abstract|void|int|double|char|boolean|String|new|return|if|else|for|while|switch|case|default|break|try|catch|finally|throw|throws|this|super|instanceof|import|package|null|true|false',
 'verilog': 'module|endmodule|input|output|inout|wire|reg|assign|always|initial|begin|end|case|endcase|default|posedge|negedge|parameter|integer|if|else|for|while|task|endtask|function|endfunction',
 'python': 'def|class|return|if|elif|else|for|while|in|import|from|as|with|try|except|finally|lambda|None|True|False|and|or|not',
 'plain': 'if|else|for|while|do|return|then|and|or|not',
}
KW = r'\b(%s)\b' % KWS.get(LANG, KWS['plain'])
CMT = r'#[^\n]*' if LANG == 'python' else r'//[^\n]*'

def hl(src, title):
    toks = []
    h = html.escape(src.strip('\n'), quote=False)
    def keep(cls):
        def f(m):
            toks.append('<span class="%s">%s</span>' % (cls, m.group(0)))
            # placeholder uses capital letters A-J, never digits or lower case: the number and keyword regexes below would corrupt them
            return '\x00' + ''.join(chr(65 + int(d)) for d in str(len(toks) - 1)) + '\x01'
        return f
    h = re.sub(CMT, keep('c'), h)
    h = re.sub(r'/\*.*?\*/', keep('c'), h, flags=re.DOTALL)
    h = re.sub(r'"[^"\n]*"', keep('t'), h)
    if LANG == 'c': h = re.sub(r'^(#\w+)', r'<span class="k">\1</span>', h, flags=re.MULTILINE)
    h = re.sub(KW, r'<span class="k">\1</span>', h)
    if LANG != 'plain': h = re.sub(r'(?<![\w"#&;])(\d+(\.\d+)?)\b', r'<span class="n">\1</span>', h)
    h = re.sub(r'\x00([A-J]+)\x01', lambda m: toks[int(''.join(str(ord(c) - 65) for c in m.group(1)))], h)
    return '<pre class="kod">' + ('<span class="ba">%s</span>' % title if title else '') + h + '</pre>'

parts = sorted(glob.glob('p[0-9]*.html'), key=lambda f: int(re.findall(r'\d+', f)[0]))
def read(path):
    with open(path, encoding='utf8') as f:
        return f.read()


s = read('head.html') + ''.join(read(p) for p in parts) + '\n</main></body></html>\n'
s = re.sub(r'<pre class="kod"(?: data-t="([^"]*)")?>(.*?)</pre>', lambda m: hl(m.group(2), m.group(1)), s, flags=re.DOTALL)
with open('notlar.html', 'w', encoding='utf8') as f:
    f.write(s)
CHROME = next((c for c in ('google-chrome', 'chromium', 'chromium-browser') if shutil.which(c)), None)
if not CHROME:
    sys.exit('google-chrome veya chromium gerekli')
subprocess.run([CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                '--print-to-pdf=' + OUT, 'file://' + os.path.abspath('notlar.html')], check=True, capture_output=True)
def missing_images(page):
    return [src for src in re.findall(r'<img[^>]*\ssrc="([^"]+)"', page)
            if not src.startswith(('data:', 'http')) and not os.path.exists(src)]


print('parts:', parts, '| pdf:', OUT)
print('kayip gorsel:', missing_images(s) or 0)
print((subprocess.run(['pdfinfo', OUT], capture_output=True, text=True, check=False).stdout.split('Pages:')[1].split('\n')[0].strip() if shutil.which('pdfinfo') else '? (pdfinfo yok)'), 'pages;',
      'TODO|FIXME:', len(re.findall('TODO|FIXME', s)), '| stray placeholders:', s.count('\x00'))
