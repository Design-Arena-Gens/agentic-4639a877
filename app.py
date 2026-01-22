from flask import Flask, render_template, request, send_file, jsonify
import marshal
import zlib
import base64
import random
import codecs
import binascii
import os
import tempfile
from io import BytesIO

app = Flask(__name__)

class PythonObfuscator:
    def __init__(self, layers=50):
        self.layers = layers
        self.xor_keys = [random.randint(1, 255) for _ in range(layers)]

    def xor_encrypt(self, data, key):
        if isinstance(data, str):
            data = data.encode()
        return bytes([b ^ key for b in data])

    def string_to_hex_escape(self, s):
        return ''.join(f'\\x{ord(c):02x}' for c in s)

    def add_junk_code(self, code):
        junk_functions = []
        for i in range(random.randint(5, 15)):
            func_name = f"_{''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=random.randint(8, 16)))}"
            junk_ops = []
            for _ in range(random.randint(10, 30)):
                ops = [
                    f"_ = {random.randint(1000, 99999)} * {random.randint(1000, 99999)}",
                    f"_ = '{self.string_to_hex_escape(''.join(random.choices('abcdefgh', k=20)))}'",
                    f"_ = [{', '.join(str(random.randint(1, 1000)) for _ in range(10))}]",
                ]
                op = random.choice(ops)
                junk_ops.append(f"    {op}")
            junk_functions.append(f"def {func_name}():\n" + "\n".join(junk_ops))

        return "\n".join(junk_functions) + "\n\n" + code

    def add_anti_debug(self, code):
        anti_debug = """
import sys
import os

def _check_debugger():
    if hasattr(sys, 'gettrace') and sys.gettrace() is not None:
        os._exit(1)
    try:
        import inspect
        frame = inspect.currentframe()
        if frame.f_back.f_back:
            os._exit(1)
    except:
        pass

_check_debugger()
"""
        return anti_debug + "\n" + code

    def obfuscate(self, source_code, use_junk=True, use_control_flow=True, use_string_enc=True):
        code = source_code

        if use_junk:
            code = self.add_junk_code(code)

        code = self.add_anti_debug(code)

        # Compile to bytecode
        code_obj = compile(code, '<obfuscated>', 'exec')
        payload = marshal.dumps(code_obj)

        # Apply layers
        decode_chain = ["exec(marshal.loads({}))"]

        for i in range(self.layers - 1):
            layer_type = random.choice(['zlib', 'base64', 'xor', 'reverse'])

            if layer_type == 'zlib':
                payload = zlib.compress(payload, 9)
                decode_chain.insert(0, "zlib.decompress({})")

            elif layer_type == 'base64':
                payload = base64.b64encode(payload)
                decode_chain.insert(0, "base64.b64decode({})")

            elif layer_type == 'xor':
                key = self.xor_keys[i % len(self.xor_keys)]
                payload = self.xor_encrypt(payload, key)
                decode_chain.insert(0, f"bytes([b^{key} for b in {{}}])")

            elif layer_type == 'reverse':
                payload = payload[::-1]
                decode_chain.insert(0, "{}[::-1]")

        # Final base64 encoding
        final_payload = base64.b64encode(payload).decode()

        # Generate stub code
        var_init = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=8))
        stub = f"""# الذئب الأبيض @j49_c
import marshal,zlib,base64
{var_init}=base64.b64decode('{final_payload}')
"""

        current_var = var_init
        for step in decode_chain:
            var_name = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=8))
            formatted_step = step.replace('{}', current_var)
            stub += f"{var_name}={formatted_step}\n"
            current_var = var_name

        return stub

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/obfuscate', methods=['POST'])
def obfuscate():
    try:
        source_code = request.form.get('source_code', '')
        layers = int(request.form.get('layers', 50))
        use_junk = request.form.get('use_junk') == 'true'
        use_control_flow = request.form.get('use_control_flow') == 'true'
        use_string_enc = request.form.get('use_string_enc') == 'true'

        if not source_code:
            return jsonify({'error': 'No source code provided'}), 400

        layers = max(10, min(200, layers))

        obfuscator = PythonObfuscator(layers=layers)
        obfuscated = obfuscator.obfuscate(source_code, use_junk, use_control_flow, use_string_enc)

        output = BytesIO()
        output.write(obfuscated.encode())
        output.seek(0)

        return send_file(
            output,
            mimetype='text/x-python',
            as_attachment=True,
            download_name='obfuscated.py'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
