#!/usr/bin/env python3
"""python3 diagrams/gen.py writes each diagram as drawio and PNG, light and dark, into public/images."""
import base64
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ICONS = HERE / 'icons'
IMAGES = HERE.parent / 'public' / 'images'
FONT = 'Red Hat Display'
THEMES = {
    'light': dict(bg='#FFFFFF', panel='#F6F6F8', pstroke='#D2D2D2', card='#FFFFFF', cstroke='#CFCFD4',
                  ink='#151515', muted='#4D4D4D', line='#6A6E73', accent='#2E8A8A'),
    'dark': dict(bg='#0A0A0A', panel='#141414', pstroke='#2E2E2E', card='#1C1C1C', cstroke='#3A3A3A',
                 ink='#E5E5E5', muted='#A3A3A3', line='#8A8A8A', accent='#9AD8D8'),
}


def q(s):
    return escape(s, {'"': '&quot;'})


class Diagram:
    def __init__(self, name, w, h, theme):
        self.name, self.w, self.h, self.theme, self.t = name, w, h, theme, THEMES[theme]
        self.cells, self.n = [], 0

    def _v(self, value, x, y, w, h, style):
        self.n += 1
        self.cells.append(f'<mxCell id="c{self.n}" value="{q(value)}" style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return f'c{self.n}'

    def text(self, s, x, y, w, h, size=18, color=None, align='left', vertical=False):
        return self._v(s, x, y, w, h, f'text;html=1;whiteSpace=wrap;fontFamily={FONT};fontSize={size};'
                       f'fontColor={color or self.t["ink"]};align={align};verticalAlign=middle;'
                       + ('horizontal=0;' if vertical else ''))

    def rich(self, title, sub, x, y, w, h, size=20):
        return self.text(f'<b>{title}</b><br><font style="font-size:16px" color="{self.t["muted"]}">{sub}</font>',
                         x, y, w, h, size=size)

    def icon(self, name, x, y, size=46):
        data = (ICONS / f'{name}.svg').read_bytes().replace(b'<svg ', f'<svg fill="{self.t["ink"]}" '.encode(), 1)
        uri = 'data:image/svg+xml,' + base64.b64encode(data).decode()
        return self._v('', x, y, size, size, f'image;aspect=fixed;html=1;image={uri};')

    def panel(self, title, x, y, w, h, icon=None, strong=False):
        t = self.t
        self._v('', x, y, w, h, f'rounded=1;arcSize=2;absoluteArcSize=1;html=1;fillColor={t["panel"]};'
                f'strokeColor={t["accent"] if strong else t["pstroke"]};strokeWidth={2 if strong else 1.5};')
        tx = x + 18
        if icon:
            self.icon(icon, x + 18, y + 14, 34)
            tx = x + 62
        if title:
            self.text(f'<b>{title}</b>', tx, y + 12, w - (tx - x) - 14, 38, size=24 if strong else 22)

    def row(self, title, x, y, w, h=130):
        """Panel with its title rotated in a left gutter, so vertical edges never cross it."""
        self.panel('', x, y, w, h)
        self.text(f'<b>{title}</b>', x + 6, y, 40, h, size=20, align='center', vertical=True)
        return y + (h - 86) / 2

    def node(self, icon, title, sub, x, y, w, h=86):
        t = self.t
        cid = self._v('', x, y, w, h, f'rounded=1;arcSize=12;absoluteArcSize=1;html=1;fillColor={t["card"]};'
                      f'strokeColor={t["cstroke"]};strokeWidth=1.25;')
        self.icon(icon, x + 16, y + (h - 46) / 2)
        self.rich(title, sub, x + 74, y + 4, w - 80, h - 8)
        return cid

    def badge(self, n, label, x, y):
        t = self.t
        self._v(str(n), x - 17, y - 17, 34, 34, f'ellipse;html=1;fillColor={t["bg"]};strokeColor={t["accent"]};'
                f'strokeWidth=2;fontFamily={FONT};fontSize=18;fontStyle=1;fontColor={t["ink"]};')
        if label:
            self.text(f'<b>{label}</b>', x + 24, y - 12, 150, 24, size=17, color=t['accent'])

    def edge(self, a, b, ex, en, accent=False, dashed=False, both=False, label='', plain=False):
        t = self.t
        color = t['accent'] if accent else t['line']
        st = (f'edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;endSize=7;'
              f'strokeColor={color};strokeWidth=2;fontFamily={FONT};fontSize=16;fontStyle=1;'
              f'fontColor={color};labelBackgroundColor={t["panel"]};'
              f'exitX={ex[0]};exitY={ex[1]};exitDx=0;exitDy=0;entryX={en[0]};entryY={en[1]};entryDx=0;entryDy=0;'
              + ('dashed=1;dashPattern=6 4;' if dashed else '') + ('startArrow=block;startFill=1;startSize=7;' if both else '')
              + ('endArrow=none;' if plain else ''))
        self.n += 1
        self.cells.append(f'<mxCell id="c{self.n}" value="{q(label)}" style="{st}" edge="1" parent="1" source="{a}" '
                          f'target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')

    def services(self, y, items, w=1206):
        self.panel('', 20, y, w, 90)
        self.text('<b>Cluster services</b>', 40, y + 25, 170, 40, size=20)
        for i, (ic, title, sub) in enumerate(items):
            x = 240 + i * 335
            self.icon(ic, x, y + 25, 40)
            self.rich(title, sub, x + 52, y + 19, 270, 52, size=18)

    def render(self):
        xml = (f'<mxfile host="drawio"><diagram name="{self.name}" id="{self.name}"><mxGraphModel dx="{self.w}" '
               f'dy="{self.h}" grid="1" gridSize="10" page="1" pageWidth="{self.w}" pageHeight="{self.h}" '
               f'background="{self.t["bg"]}"><root><mxCell id="0"/><mxCell id="1" parent="0"/>' + ''.join(self.cells)
               + '</root></mxGraphModel></diagram></mxfile>')
        src = HERE / f'{self.name}-{self.theme}.drawio'
        src.write_text(xml)
        png = IMAGES / f'{self.name}-{self.theme}.png'
        subprocess.run(['drawio', '-x', '-f', 'png', '-s', '2', '-o', str(png), str(src)], check=True,
                       capture_output=True)
        print(png)


def networking(theme):
    d = Diagram('gpu-cluster-networking', 1246, 1050, theme)
    t = d.t
    cw, cx = 230, [100, 356, 656, 956]
    down, up, right, left = (0.5, 1), (0.5, 0), (1, 0.5), (0, 0.5)

    d.panel('GPU worker node', 20, 20, 1206, 760, icon='rh-server', strong=True)
    d.row('Pod', 40, 80, 1166, h=170)
    d._v('', 90, 88, 1106, 154, f'rounded=1;arcSize=3;absoluteArcSize=1;html=1;fillColor=none;'
         f'strokeColor={t["line"]};strokeWidth=1.5;dashed=1;dashPattern=6 4;')
    d.text('<b>container-0</b>', 104, 92, 200, 26, size=17, color=t['muted'])
    d.text('container-1 to container-m share eth0', 780, 92, 400, 26, size=16, color=t['muted'], align='right')
    y = 132
    eth0 = d.node('rh-link', 'eth0', 'default network', cx[0], y, cw)
    net0 = d.node('rh-link', 'net0', 'RDMA VF', cx[1], y, cw)
    gpus = d.node('rh-gpu', 'GPUs', 'nvidia.com/gpu: 8', cx[2], y, cw)
    net1 = d.node('rh-link', 'net1', 'storage VLAN', cx[3], y, cw)
    for n, c in ((1, cx[0]), (2, cx[1]), (3, cx[3])):
        d.badge(n, '', c + cw - 26, y + 26)

    y = d.row('Plugins', 40, 270, 1166)
    ovs = d.node('rh-hub', 'Open vSwitch', 'pod network', cx[0], y, cw)
    sriov = d.node('rh-hub', 'SR-IOV CNI', 'via Multus', cx[1], y, cw)
    gdp = d.node('rh-container', 'Device plugin', 'GPUs to the pod', cx[2], y, cw)
    ipvlan = d.node('rh-hub', 'IPVLAN CNI', 'plus shared RDMA', cx[3], y, cw)

    y = d.row('NICs', 40, 420, 1166)
    mnic = d.node('rh-router-load-balancer', 'Host NIC', 'to the cluster LAN', cx[0], y, cw)
    cx7 = d.node('rh-router-load-balancer', 'ConnectX-7', 'VF3, VF4 to VFn', cx[1], y, cw)
    cx6 = d.node('rh-router-load-balancer', 'ConnectX-6', 'bond, VLAN 100', cx[3], y, cw)

    d.row('GPUs', 40, 570, 1166, h=190)
    gy = 590
    g = [d.node('rh-gpu', name, 'H100 SXM', cx[i], gy, cw) for i, name in
         enumerate(('GPU 0', 'GPU 1', 'GPU 2 to 6', 'GPU 7'))]
    nv = d._v('<b>NVLink 4.0 mesh through NVSwitch</b>, 900 GB/s bidirectional', 100, 706, 1086, 40,
              f'rounded=1;arcSize=50;html=1;whiteSpace=wrap;fillColor={t["card"]};strokeColor={t["line"]};'
              f'strokeWidth=1.5;fontFamily={FONT};fontSize=17;fontColor={t["ink"]};')

    for a, b, hot in ((eth0, ovs, False), (ovs, mnic, False),
                      (net0, sriov, True), (sriov, cx7, True),
                      (net1, ipvlan, True), (ipvlan, cx6, True)):
        d.edge(a, b, down, up, accent=hot)
    d.edge(gpus, gdp, down, up, dashed=True)
    d.edge(gdp, g[2], down, up, dashed=True)
    d.edge(g[1], cx7, up, down, accent=True, both=True, label='GDR')
    d.edge(g[3], cx6, up, down, accent=True, both=True, label='GDS')
    for i, gg in enumerate(g):
        d.edge(gg, nv, down, (round((cx[i] + cw / 2 - 100) / 1086, 4), 0), plain=True)

    d.panel('', 20, 800, 1206, 120)
    d.text('<b>Network paths</b>', 40, 840, 170, 40, size=20)
    for i, (title, sub) in enumerate((('Management', 'eth0, Open vSwitch, host NIC'),
                                      ('GPU to GPU', 'net0, SR-IOV VF on ConnectX-7, GPUDirect RDMA'),
                                      ('GPU to storage', 'net1, IPVLAN plus RDMA on ConnectX-6, GPUDirect Storage'))):
        x = 240 + i * 330
        d.badge(i + 1, '', x + 17, 860)
        d.rich(title, sub, x + 46, 818, 270, 84, size=18)

    d.services(940, (('rh-gpu', 'NVIDIA GPU Operator', 'drivers and device plugin'),
                     ('rh-network-automation', 'NVIDIA Network Operator', 'OFED, SR-IOV, rdma/rdma_vf'),
                     ('rh-shield', 'Gatekeeper', 'RDMA VFs by namespace tier')))
    return d


def stack(theme):
    d = Diagram('gpu-communication-stack', 1246, 830, theme)
    cw, gap, x0 = 224, 12, 250
    cx = [x0 + i * (cw + gap) for i in range(4)]
    layers = [
        (5, 'Frameworks', [('rh-ai-ml', 'PyTorch', 'distributed training'), ('rh-ai-inference', 'vLLM', 'inference serving')],
         'TP, PP, EP and DP<br>across GPUs'),
        (4, 'Libraries', [('rh-books-multiple', 'NCCL', 'collectives'), ('rh-gear', 'UCX', 'picks transport'),
                          ('rh-gpu', 'NVSHMEM', 'GPU to GPU memory'), ('rh-ai-inference', 'NIXL', 'KV-cache transfer')], ''),
        (3, 'Transport', [('rh-speedometer', 'InfiniBand', 'NDR, low latency'), ('rh-telecommunications', 'RoCE', 'RDMA over Ethernet')],
         'NIC reads and writes<br>remote memory'),
        (2, 'Adapters', [('rh-router-load-balancer', 'ConnectX-7', '400 Gb/s, SR-IOV'),
                         ('rh-server', 'BlueField-3', 'DPU offload')], ''),
        (1, 'Drivers', [('rh-toolbox', 'MLNX_OFED', 'verbs, RDMA CM'), ('rh-toolbox', 'DOCA', 'on BlueField DPUs')], ''),
    ]
    d.panel('GPU communication stack', 20, 20, 1206, 700, icon='rh-layered', strong=True)
    top, h, step = 80, 112, 124
    for i, (n, name, cards, note) in enumerate(layers):
        y = top + i * step
        d.panel('', 40, y, 1166 if i < 2 else 900, h)
        d.badge(n, '', 74, y + h / 2)
        d.text(f'<b>{name}</b>', 102, y, 140, h, size=21)
        for j, (ic, title, sub) in enumerate(cards):
            d.node(ic, title, sub, cx[j], y + (h - 86) / 2, cw)
        if note:
            nw = 2 * cw + gap if i < 2 else 940 - cx[2] - 10
            d.text(note, cx[2], y, nw, h, size=17, color=d.t['muted'], align='center')

    gy = top + 2 * step
    d.panel('GPUDirect', 960, gy, 246, 3 * step - (step - h), strong=True)
    d.rich('GPUDirect RDMA', 'remote NIC to GPU memory', 978, gy + 60, 214, 70, size=19)
    d.rich('GPUDirect Storage', 'NVMe and NFS to GPU memory', 978, gy + 150, 214, 70, size=19)
    d.text('No staging through system RAM. GPU and NIC share a PCIe switch.', 978, gy + 240, 214, 90,
           size=16, color=d.t['muted'])

    d.services(740, (('rh-gpu', 'NVIDIA GPU Operator', 'drivers and device plugin'),
                     ('rh-network-automation', 'NVIDIA Network Operator', 'OFED, RDMA, SR-IOV')))
    return d


def paths(theme):
    d = Diagram('gpu-network-paths', 1246, 710, theme)
    cw, gap, x0 = 216, 22, 39
    cx = [x0 + j * (cw + gap) for j in range(5)]
    right, left = (1, 0.5), (0, 0.5)
    lanes = [
        ('Management', False, [('rh-link', 'eth0', 'pod interface'), ('rh-hub', 'Open vSwitch', 'pod network'),
                               ('rh-router-load-balancer', 'Host NIC', 'kernel TCP/IP'),
                               ('rh-hub', 'Cluster LAN', 'routed network'), ('rh-server', 'API server', 'and other pods')],
         'Kernel TCP/IP: the CPU handles every packet. Fine for API calls, health checks and control traffic.'),
        ('GPU to GPU', True, [('rh-gpu', 'GPU memory', 'node A'), ('rh-router-load-balancer', 'ConnectX-7', 'VF as net0'),
                              ('rh-telecommunications', 'GPU fabric', 'InfiniBand or RoCE'),
                              ('rh-router-load-balancer', 'ConnectX-7', 'VF on node B'), ('rh-gpu', 'GPU memory', 'node B')],
         'RDMA with kernel bypass. GPUDirect RDMA lets the NIC read and write GPU memory directly, driven by NCCL.'),
        ('GPU to storage', True, [('rh-gpu', 'GPU memory', 'GPUDirect Storage'), ('rh-link', 'net1', 'IPVLAN + RDMA'),
                                  ('rh-router-load-balancer', 'ConnectX-6', 'bond'),
                                  ('rh-hub', 'VLAN 100', 'storage network'), ('rh-server', 'Storage', 'NFS or NVMe-oF')],
         'NFS over RDMA or NVMe-oF lands data in GPU memory with no bounce buffer. Without RDMA, GDS copies through system RAM.'),
    ]
    for i, (title, hot, hops, note) in enumerate(lanes):
        y = 20 + i * 230
        d.panel('', 20, y, 1206, 210)
        d.badge(i + 1, '', 54, y + 32)
        d.text(f'<b>{title}</b>', 84, y + 13, 600, 38, size=22)
        ids = [d.node(ic, t, sub, cx[j], y + 62, cw) for j, (ic, t, sub) in enumerate(hops)]
        for a, b in zip(ids, ids[1:]):
            d.edge(a, b, right, left, accent=hot, plain=True)
        d.text(note, 39, y + 160, 1168, 36, size=17, color=d.t['muted'])
    return d


if __name__ == '__main__':
    for build in (networking, paths, stack):
        for theme in THEMES:
            build(theme).render()
