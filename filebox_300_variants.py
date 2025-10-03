import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog,
    QListWidget, QTextEdit, QLineEdit, QComboBox, QMessageBox, QAbstractItemView
)
import base64
import urllib.parse
import re

APP_TITLE = "FileBox — Pipelines: Multiple Encryption / Encoding / Obfuscation"

# ------------------ Methods ------------------
ENCODINGS = [
    'base16', 'base32', 'base64', 'base128', 'base256', 'ascii', 'unicode', 'url', 'binary'
]
SIMPLE_ENCRYPTIONS = ['XOR-1', 'XOR-2', 'ROT13', 'ADD-1', 'ADD-5', 'SUB-1', 'SUB-5']
OBFUSCATIONS = [
    'none', 'alpha_noise', 'numeric_noise', 'reverse_chunks', 'interleave_token',
    'zero_width', 'leet', 'wrap_tags', 'hex_sprinkle', 'url_escape_tokens',
    'delimiter_dot', 'swap_nibbles', 'xor_mask_text', 'repeat_chars', 'sandwich_tokens',
    'insert_seq_cycle', 'base64_noise'
]

# ------------------ Simple encrypt/decrypt ------------------
def simple_encrypt(data: bytes, method: str) -> bytes:
    if 'XOR' in method:
        key = int(method.split('-')[1])
        return bytes([b ^ key for b in data])
    if method == 'ROT13':
        return bytes([(b - 65 + 13) % 26 + 65 if 65 <= b <= 90 else (b - 97 + 13) % 26 + 97 if 97 <= b <= 122 else b for b in data])
    if 'ADD' in method:
        val = int(method.split('-')[1])
        return bytes([(b + val) % 256 for b in data])
    if 'SUB' in method:
        val = int(method.split('-')[1])
        return bytes([(b - val) % 256 for b in data])
    return data

def simple_decrypt(data: bytes, method: str) -> bytes:
    if 'XOR' in method:
        key = int(method.split('-')[1])
        return bytes([b ^ key for b in data])
    if method == 'ROT13':
        return simple_encrypt(data, method)
    if 'ADD' in method:
        val = int(method.split('-')[1])
        return bytes([(b - val) % 256 for b in data])
    if 'SUB' in method:
        val = int(method.split('-')[1])
        return bytes([(b + val) % 256 for b in data])
    return data

# ------------------ Base128 & Base256 ----------------n
BASE128_OFFSET = 0x0300

def base128_encode(data: bytes) -> str:
    bits = ''.join(f'{b:08b}' for b in data)
    pad = (7 - (len(bits) % 7)) % 7
    bits += '0' * pad
    chars = []
    for i in range(0, len(bits), 7):
        val = int(bits[i:i+7], 2)
        chars.append(chr(BASE128_OFFSET + val))
    return ''.join(chars) + chr(0xE000 + pad)

def base128_decode(s: str) -> bytes:
    if not s:
        return b''
    pad = ord(s[-1]) - 0xE000
    chars = s[:-1]
    bits = ''
    for c in chars:
        val = ord(c) - BASE128_OFFSET
        bits += f'{val:07b}'
    if pad:
        bits = bits[:-pad]
    if not bits:
        return b''
    b_len = (len(bits) + 7) // 8
    num = int(bits, 2)
    return num.to_bytes(b_len, 'big')

def base256_encode(data: bytes) -> str:
    return data.decode('latin-1')

def base256_decode(s: str) -> bytes:
    return s.encode('latin-1')

# ------------------ Encoding/Decoding dispatcher ------------------

def encode_data_to_text(data: bytes, method: str) -> str:
    if method == 'base16': return base64.b16encode(data).decode('ascii')
    if method == 'base32': return base64.b32encode(data).decode('ascii')
    if method == 'base64': return base64.b64encode(data).decode('ascii')
    if method == 'base128': return base128_encode(data)
    if method == 'base256': return base256_encode(data)
    if method == 'ascii': return data.decode('ascii', errors='ignore')
    if method == 'unicode': return data.decode('utf-8', errors='ignore')
    if method == 'url': return base64.urlsafe_b64encode(data).decode('ascii')
    if method == 'binary': return ''.join(f'{b:08b}' for b in data)
    return data.decode('utf-8', errors='ignore')

def decode_text_to_data(text: str, method: str) -> bytes:
    if method == 'base16': return base64.b16decode(text)
    if method == 'base32': return base64.b32decode(text)
    if method == 'base64': return base64.b64decode(text)
    if method == 'base128': return base128_decode(text)
    if method == 'base256': return base256_decode(text)
    if method == 'ascii': return text.encode('ascii', errors='ignore')
    if method == 'unicode': return text.encode('utf-8', errors='ignore')
    if method == 'url': return base64.urlsafe_b64decode(text)
    if method == 'binary': return int(text,2).to_bytes((len(text)+7)//8,'big')
    return text.encode('utf-8')

# ------------------ Obfuscations (many reversible) ------------------
ALPHA_NOISE = 'IIIIIlllIII'
NUMERIC_SEQUENCE = ['/45/','/545/','/8548/']
ZERO_WIDTH = '\u200b'
LEET_MAP = {'a':'4','e':'3','i':'1','o':'0','s':'5','t':'7'}
REV_LEET = {v:k for k,v in LEET_MAP.items()}
SEQ_CYCLE = ['/45/','/545/','/8548/','/99/']

def obf_alpha_noise(s: str) -> str:
    parts = [s[i:i+5] for i in range(0, len(s), 5)]
    return ALPHA_NOISE.join(parts)

def deobf_alpha_noise(s: str) -> str:
    return s.replace(ALPHA_NOISE, '')

def obf_numeric_noise(s: str) -> str:
    parts = [s[i:i+7] for i in range(0, len(s), 7)]
    out = []
    for i, p in enumerate(parts):
        out.append(p)
        out.append(NUMERIC_SEQUENCE[i % len(NUMERIC_SEQUENCE)])
    return ''.join(out)

def deobf_numeric_noise(s: str) -> str:
    for token in NUMERIC_SEQUENCE:
        s = s.replace(token, '')
    return s

def obf_reverse_chunks(s: str, chunk=4) -> str:
    parts = [s[i:i+chunk] for i in range(0, len(s), chunk)]
    return ''.join(p[::-1] for p in parts)

def deobf_reverse_chunks(s: str, chunk=4) -> str:
    parts = [s[i:i+chunk] for i in range(0, len(s), chunk)]
    return ''.join(p[::-1] for p in parts)

def obf_interleave_token(s: str, token='|~|') -> str:
    return token.join(list(s))

def deobf_interleave_token(s: str, token='|~|') -> str:
    return s.replace(token, '')

def obf_zero_width(s: str) -> str:
    parts = [s[i:i+3] for i in range(0, len(s), 3)]
    return ZERO_WIDTH.join(parts)

def deobf_zero_width(s: str) -> str:
    return s.replace(ZERO_WIDTH, '')

def obf_leet(s: str) -> str:
    return ''.join(LEET_MAP.get(ch.lower(), ch) for ch in s)

def deobf_leet(s: str) -> str:
    out = []
    for ch in s:
        out.append(REV_LEET.get(ch, ch))
    return ''.join(out)

def obf_wrap_tags(s: str, tag='x') -> str:
    parts = [s[i:i+10] for i in range(0, len(s), 10)]
    return ''.join(f'<{tag}>{p}</{tag}>' for p in parts)

def deobf_wrap_tags(s: str, tag='x') -> str:
    return re.sub(rf'</?{tag}>', '', s)

def obf_hex_sprinkle(s: str) -> str:
    parts = [s[i:i+6] for i in range(0, len(s), 6)]
    out = []
    for i,p in enumerate(parts):
        token = f'#{(i*31)%256:02X}'
        out.append(p)
        out.append(token)
    return ''.join(out)

def deobf_hex_sprinkle(s: str) -> str:
    return re.sub(r'#[0-9A-F]{2}', '', s)

def obf_url_escape_tokens(s: str) -> str:
    return urllib.parse.quote(s, safe='')

def deobf_url_escape_tokens(s: str) -> str:
    return urllib.parse.unquote(s)

def obf_delimiter_dot(s: str) -> str:
    return '.'.join([s[i:i+3] for i in range(0, len(s), 3)])

def deobf_delimiter_dot(s: str) -> str:
    return s.replace('.', '')

def obf_swap_nibbles(s: str) -> str:
    b = s.encode('latin-1', errors='ignore')
    swapped = bytes([((byte & 0x0F) << 4) | ((byte & 0xF0) >> 4) for byte in b])
    return swapped.decode('latin-1')

def deobf_swap_nibbles(s: str) -> str:
    return obf_swap_nibbles(s)

def obf_xor_mask_text(s: str, key=0x55) -> str:
    b = s.encode('latin-1', errors='ignore')
    masked = bytes([byte ^ key for byte in b])
    return masked.decode('latin-1')

def deobf_xor_mask_text(s: str, key=0x55) -> str:
    return obf_xor_mask_text(s, key)

def obf_repeat_chars(s: str) -> str:
    return ''.join(ch*2 for ch in s)

def deobf_repeat_chars(s: str) -> str:
    return s[::2]

def obf_sandwich_tokens(s: str) -> str:
    parts = [s[i:i+8] for i in range(0, len(s), 8)]
    return ''.join(f'<<{p}>>' for p in parts)

def deobf_sandwich_tokens(s: str) -> str:
    return s.replace('<<','').replace('>>','')

def obf_insert_seq_cycle(s: str) -> str:
    parts = [s[i:i+4] for i in range(0, len(s), 4)]
    out = []
    for i,p in enumerate(parts):
        out.append(p)
        out.append(SEQ_CYCLE[i%len(SEQ_CYCLE)])
    return ''.join(out)

def deobf_insert_seq_cycle(s: str) -> str:
    for t in SEQ_CYCLE:
        s = s.replace(t,'')
    return s

def obf_base64_noise(s: str) -> str:
    parts = [s[i:i+8] for i in range(0, len(s), 8)]
    return 'NN'.join(parts)

def deobf_base64_noise(s: str) -> str:
    return s.replace('NN','')

# mapping dispatchers for individual obfuscations
OBFUSCATE_FUNCS = {
    'alpha_noise': obf_alpha_noise,
    'numeric_noise': obf_numeric_noise,
    'reverse_chunks': obf_reverse_chunks,
    'interleave_token': obf_interleave_token,
    'zero_width': obf_zero_width,
    'leet': obf_leet,
    'wrap_tags': obf_wrap_tags,
    'hex_sprinkle': obf_hex_sprinkle,
    'url_escape_tokens': obf_url_escape_tokens,
    'delimiter_dot': obf_delimiter_dot,
    'swap_nibbles': obf_swap_nibbles,
    'xor_mask_text': obf_xor_mask_text,
    'repeat_chars': obf_repeat_chars,
    'sandwich_tokens': obf_sandwich_tokens,
    'insert_seq_cycle': obf_insert_seq_cycle,
    'base64_noise': obf_base64_noise
}
DEOBFUSCATE_FUNCS = {
    'alpha_noise': deobf_alpha_noise,
    'numeric_noise': deobf_numeric_noise,
    'reverse_chunks': deobf_reverse_chunks,
    'interleave_token': deobf_interleave_token,
    'zero_width': deobf_zero_width,
    'leet': deobf_leet,
    'wrap_tags': deobf_wrap_tags,
    'hex_sprinkle': deobf_hex_sprinkle,
    'url_escape_tokens': deobf_url_escape_tokens,
    'delimiter_dot': deobf_delimiter_dot,
    'swap_nibbles': deobf_swap_nibbles,
    'xor_mask_text': deobf_xor_mask_text,
    'repeat_chars': deobf_repeat_chars,
    'sandwich_tokens': deobf_sandwich_tokens,
    'insert_seq_cycle': deobf_insert_seq_cycle,
    'base64_noise': deobf_base64_noise
}

# ------------------ Pipeline helpers (allow multiple selected ops) ------------------

def apply_encryption_pipeline(data: bytes, methods: list) -> bytes:
    out = data
    for m in methods:
        out = simple_encrypt(out, m)
    return out

def apply_encoding_pipeline(data: bytes, methods: list) -> str:
    # methods is ordered list; each encoding consumes bytes and returns text
    text = None
    current_bytes = data
    for i, m in enumerate(methods):
        text = encode_data_to_text(current_bytes, m)
        # for next encoding, convert text to bytes (utf-8)
        current_bytes = text.encode('utf-8')
    return text if text is not None else ''

def reverse_encoding_pipeline(text: str, methods: list) -> bytes:
    # methods applied in order E1,E2,...,EN. To reverse, do DN,...,D1
    cur_text = text
    for m in reversed(methods):
        b = decode_text_to_data(cur_text, m)  # yields bytes
        # after decoding, if there are still earlier encodings, those expect text, so decode bytes to utf-8
        cur_text = b.decode('utf-8')
    # after final decode, return bytes
    return cur_text.encode('utf-8') if cur_text is not None else b''

def apply_obfuscation_pipeline(text: str, methods: list) -> str:
    out = text
    for m in methods:
        if m == 'none': continue
        out = OBFUSCATE_FUNCS.get(m, lambda s: s)(out)
    return out

def reverse_obfuscation_pipeline(text: str, methods: list) -> str:
    out = text
    for m in reversed(methods):
        if m == 'none': continue
        out = DEOBFUSCATE_FUNCS.get(m, lambda s: s)(out)
    return out

# ------------------ UI ------------------
class FileBoxUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setMinimumSize(1100,850)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # file selector
        self.path_line = QLineEdit()
        browse_btn = QPushButton('Browse file...')
        browse_btn.clicked.connect(self.on_browse)
        layout.addWidget(self.path_line)
        layout.addWidget(browse_btn)

        # multi-select lists
        layout.addWidget(QLabel('Select one or more Encryption methods (applied in list order)'))
        self.enc_list = QListWidget()
        self.enc_list.addItems(SIMPLE_ENCRYPTIONS)
        self.enc_list.setSelectionMode(QAbstractItemView.MultiSelection)
        layout.addWidget(self.enc_list)

        layout.addWidget(QLabel('Select one or more Encoding methods (applied in order)'))
        self.encoding_list = QListWidget()
        self.encoding_list.addItems(ENCODINGS)
        self.encoding_list.setSelectionMode(QAbstractItemView.MultiSelection)
        layout.addWidget(self.encoding_list)

        layout.addWidget(QLabel('Select one or more Obfuscation methods (applied in order)'))
        self.obf_list = QListWidget()
        self.obf_list.addItems(OBFUSCATIONS)
        self.obf_list.setSelectionMode(QAbstractItemView.MultiSelection)
        layout.addWidget(self.obf_list)

        # buttons
        btn_row = QHBoxLayout()
        enc_btn = QPushButton('Encrypt -> Encode -> Obfuscate')
        enc_btn.clicked.connect(self.encrypt_pipeline)
        dec_btn = QPushButton('Deobfuscate -> Decode -> Decrypt')
        dec_btn.clicked.connect(self.decrypt_pipeline)
        btn_row.addWidget(enc_btn)
        btn_row.addWidget(dec_btn)
        layout.addLayout(btn_row)

        # log / preview
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log)

    def log_append(self, text):
        self.log.append(text)

    def on_browse(self):
        fn,_ = QFileDialog.getOpenFileName(self,'Choose file')
        if fn:
            self.path_line.setText(fn); self.log_append(f'Selected file: {fn}')

    def get_selected_ordered(self, widget: QListWidget) -> list:
        # return items in the order they appear in the list
        selected = [item.text() for item in widget.selectedItems()]
        all_items = [widget.item(i).text() for i in range(widget.count())]
        # keep order of all_items
        return [it for it in all_items if it in selected]

    def encrypt_pipeline(self):
        infile = Path(self.path_line.text())
        if not infile.exists():
            QMessageBox.warning(self, 'No file', 'Select an input file')
            return
        enc_methods = self.get_selected_ordered(self.enc_list)
        encoding_methods = self.get_selected_ordered(self.encoding_list)
        obf_methods = self.get_selected_ordered(self.obf_list)
        with open(infile, 'rb') as f:
            data = f.read()

        # apply encryptions
        enc_bytes = apply_encryption_pipeline(data, enc_methods)
        # apply encodings sequentially
        text = apply_encoding_pipeline(enc_bytes, encoding_methods) if encoding_methods else enc_bytes.decode('latin-1')
        # apply obfuscations sequentially
        obf_text = apply_obfuscation_pipeline(text, obf_methods)

        out,_ = QFileDialog.getSaveFileName(self, 'Save output as...')
        if out:
            # decide write encoding: if final obfuscation or encoding requires latin-1, use latin-1
            use_latin1 = 'base256' in encoding_methods or any(m in ('swap_nibbles','xor_mask_text') for m in obf_methods)
            if use_latin1:
                with open(out, 'w', encoding='latin-1') as fo: fo.write(obf_text)
            else:
                with open(out, 'w', encoding='utf-8') as fo: fo.write(obf_text)
            self.log_append(f'Pipeline saved -> {out}')

    def decrypt_pipeline(self):
        infile = Path(self.path_line.text())
        if not infile.exists():
            QMessageBox.warning(self, 'No file', 'Select an input file')
            return
        enc_methods = self.get_selected_ordered(self.enc_list)
        encoding_methods = self.get_selected_ordered(self.encoding_list)
        obf_methods = self.get_selected_ordered(self.obf_list)
        # read file with appropriate encoding
        use_latin1 = 'base256' in encoding_methods or any(m in ('swap_nibbles','xor_mask_text') for m in obf_methods)
        with open(infile, 'r', encoding='latin-1' if use_latin1 else 'utf-8') as f:
            obf_text = f.read()

        # reverse obfuscations
        text = reverse_obfuscation_pipeline(obf_text, obf_methods)
        # reverse encodings
        if encoding_methods:
            # after reverse_encoding_pipeline we get bytes
            try:
                decoded_bytes = reverse_encoding_pipeline(text, encoding_methods)
            except Exception as e:
                QMessageBox.critical(self, 'Decode error', str(e))
                return
        else:
            decoded_bytes = text.encode('latin-1')

        # reverse encryptions
        dec_bytes = decoded_bytes
        for m in reversed(enc_methods):
            dec_bytes = simple_decrypt(dec_bytes, m)

        out,_ = QFileDialog.getSaveFileName(self, 'Save output as...')
        if out:
            with open(out, 'wb') as fo:
                fo.write(dec_bytes)
            self.log_append(f'Pipeline output saved -> {out}')

if __name__=='__main__':
    app = QApplication(sys.argv)
    win = FileBoxUI()
    win.show()
    sys.exit(app.exec())