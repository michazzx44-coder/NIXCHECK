# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['start_all.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('data/cheat_signatures.json',     'data'),
        ('data/suspicious_processes.json', 'data'),
        ('web/templates',                  'web/templates'),
        ('web/static',                     'web/static'),
    ],
    hiddenimports=[
        'psutil', 'flask', 'flask_login', 'flask_sqlalchemy',
        'werkzeug', 'werkzeug.security', 'jinja2',
        'sqlite3', 'requests', 'threading',
        'checker.db.database', 'checker.reports.report_generator',
        'web.app',
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=['PyQt6'],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='AnticheatServer',
    debug=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,   # консоль нужна чтобы видеть ссылку
    icon=None,
)
