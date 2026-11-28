import io, os
p = r"C:\Users\61522\RiderProjects\NANO_TTS\data\mfa\m4_p1\manual_workbench\index.html"
s = io.open(p, encoding="utf-8").read()
s = s.replace("<title>NANOTTS M3 Slicing Workbench</title>", "<title>NANOTTS M4-P1 Manual Boundary Workbench</title>")
s = s.replace('<div class="t">NANOTTS M3 Slicing Workbench</div>', '<div class="t">NANOTTS M4-P1 Manual Boundary Workbench</div>')
old_filters = '''    <div class="filters">
      <button data-f="g2p" onclick="setFilter('g2p')">G2P 41</button>
      <button data-f="tone" onclick="setFilter('tone')">Tone 7</button>
      <button data-f="all" onclick="setFilter('all')">全部</button>
    </div>'''
new_filters = '''    <div class="filters">
      <button data-f="all" class="active" onclick="setFilter('all')">全部 100</button>
    </div>'''
s = s.replace(old_filters, new_filters)
s = s.replace('const LS = "nanotts_m3_slicing_v1";', 'const LS = "nanotts_m4p1_manual_v1";')
io.open(p, "w", encoding="utf-8").write(s)
print("patched", len(s))
