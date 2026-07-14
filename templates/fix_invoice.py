#!/usr/bin/env python3
# Jalankan: python3 /tmp/fix_invoice.py

import re

# ============================================================
# FIX PEMBELIAN.HTML
# ============================================================
print("=== Memproses pembelian.html ===")
path_beli = '/var/www/dombastis/templates/pembelian.html'
c = open(path_beli).read()

# Fix 1: input qty form awal - support desimal
c = c.replace(
    'type="number" name="item_jumlah[]" value="1" min="1"\n                         class="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-xs font-bold\n                                text-center focus:border-orange-500 focus:outline-none transition input-qty-beli"',
    'type="number" name="item_jumlah[]" value="1" min="0.01" step="any"\n                         class="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-xs font-bold\n                                text-center focus:border-orange-500 focus:outline-none transition input-qty-beli"'
)

# Fix 2: buatBarisB template - support desimal
c = c.replace(
    'value="${qty}" min="1"\n               class="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-xs font-bold text-center focus:border-orange-500 focus:outline-none transition input-qty-beli"',
    'value="${qty}" min="0.01" step="any"\n               class="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-xs font-bold text-center focus:border-orange-500 focus:outline-none transition input-qty-beli"'
)

# Fix 3: formatRpB - pakai parseFloat agar desimal tidak hilang
old_fmt = "function formatRpB(val) {\n    return 'Rp ' + Math.max(0, parseInt(val) || 0).toLocaleString('id-ID');\n}"
new_fmt = "function formatRpB(val) {\n    const n = Math.max(0, parseFloat(val) || 0);\n    const rounded = Math.round(n);\n    return 'Rp ' + rounded.toLocaleString('id-ID');\n}"
c = c.replace(old_fmt, new_fmt)

# Fix 4: hitungSubtotalBeli - qty pakai parseFloat
c = c.replace(
    "    const qty = parseInt(row.querySelector('.input-qty-beli').value) || 0;",
    "    const qty = parseFloat(row.querySelector('.input-qty-beli').value) || 0;"
)

# Fix 5: getTotalNominalBeli - qty pakai parseFloat
c = c.replace(
    "        total += (parseInt(row.querySelector('.input-qty-beli').value) || 0) *",
    "        total += (parseFloat(row.querySelector('.input-qty-beli').value) || 0) *"
)

open(path_beli, 'w').write(c)
print("pembelian.html OK - size:", len(c))

# Verifikasi
checks = [
    ('step="any"', 'step any untuk desimal'),
    ('parseFloat(row.querySelector', 'parseFloat untuk qty'),
    ('parseFloat(val) || 0)', 'formatRpB pakai parseFloat'),
]
for check, label in checks:
    status = '✅' if check in c else '❌'
    print(f"  {status} {label}")

# ============================================================
# FIX PENJUALAN.HTML
# ============================================================
print("\n=== Memproses penjualan.html ===")
path_jual = '/var/www/dombastis/templates/penjualan.html'
c2 = open(path_jual).read()

# Fix 1: input qty form awal penjualan - support desimal
c2 = c2.replace(
    'type="number" name="item_jumlah[]" value="1" min="1"\n                         class="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-xs font-bold\n                                text-center focus:border-[#2D5A27] focus:outline-none transition input-qty"',
    'type="number" name="item_jumlah[]" value="1" min="0.01" step="any"\n                         class="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-xs font-bold\n                                text-center focus:border-[#2D5A27] focus:outline-none transition input-qty"'
)

# Fix 2: templateBaris penjualan - support desimal
c2 = c2.replace(
    'value="${qty}" min="1"\n               class="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-xs font-bold text-center focus:border-[#2D5A27] focus:outline-none transition input-qty"',
    'value="${qty}" min="0.01" step="any"\n               class="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-xs font-bold text-center focus:border-[#2D5A27] focus:outline-none transition input-qty"'
)

# Fix 3: formatRp penjualan - pakai parseFloat
old_fmt2 = "function formatRp(val) {\n    return 'Rp ' + Math.max(0, parseInt(val) || 0).toLocaleString('id-ID');\n}"
new_fmt2 = "function formatRp(val) {\n    const n = Math.max(0, parseFloat(val) || 0);\n    const rounded = Math.round(n);\n    return 'Rp ' + rounded.toLocaleString('id-ID');\n}"
c2 = c2.replace(old_fmt2, new_fmt2)

# Fix 4: hitungSubtotal penjualan - qty pakai parseFloat
c2 = c2.replace(
    "    const qty = parseInt(row.querySelector('.input-qty').value) || 0;\n    const hrg = parseFloat(row.querySelector('.input-harga').value) || 0;",
    "    const qty = parseFloat(row.querySelector('.input-qty').value) || 0;\n    const hrg = parseFloat(row.querySelector('.input-harga').value) || 0;"
)

# Fix 5: hitungTotalNominal penjualan - qty pakai parseFloat
c2 = c2.replace(
    "        total += (parseInt(row.querySelector('.input-qty').value) || 0) *",
    "        total += (parseFloat(row.querySelector('.input-qty').value) || 0) *"
)

open(path_jual, 'w').write(c2)
print("penjualan.html OK - size:", len(c2))

checks2 = [
    ('step="any"', 'step any untuk desimal'),
    ("parseFloat(row.querySelector('.input-qty')", 'parseFloat untuk qty'),
    ('parseFloat(val) || 0)', 'formatRp pakai parseFloat'),
]
for check, label in checks2:
    status = '✅' if check in c2 else '❌'
    print(f"  {status} {label}")

# ============================================================
# FIX APP.PY - pastikan q_flt sudah benar
# ============================================================
print("\n=== Memverifikasi app.py ===")
app = open('/var/www/dombastis/app.py').read()
checks3 = [
    ('q_flt = float(q or 0)', 'qty pakai float di tambah_pembelian'),
    ('subtotal = q_flt * h_flt', 'subtotal pakai float'),
    ('q_flt:g}x', 'format qty desimal di keterangan'),
]
for check, label in checks3:
    status = '✅' if check in app else '❌ PERLU FIX'
    print(f"  {status} {label}")

# Fix app.py jika belum
if 'q_int = int(q or 0)' in app:
    print("  Fixing app.py...")
    app = app.replace('q_int = int(q or 0)', 'q_flt = float(q or 0)')
    app = app.replace('if q_int <= 0:', 'if q_flt <= 0:')
    app = app.replace('subtotal = q_int * h_flt', 'subtotal = q_flt * h_flt')
    app = app.replace('total_ekor += q_int', 'total_ekor += q_flt')
    app = app.replace(
        'baris_list.append(f"{k} ({q_int}x Rp {h_flt:,.0f})")',
        'baris_list.append(f"{k} ({q_flt:g}x Rp {h_flt:,.0f})")'
    )
    open('/var/www/dombastis/app.py', 'w').write(app)
    print("  app.py fixed!")

print("\n✅ SEMUA SELESAI! Restart gunicorn sekarang.")