import xml.etree.ElementTree as ET
import pcbnew

PCB_IN = '../../../../eda/prelayout_issue7/DRV.kicad_pcb'
PRETTY = '../../../../eda/drv_smt_issue7/Issue7.pretty'
XML_IN = '../../../../eda/drv_smt_issue7/DRV.xml'
OUT = 'DRV.kicad_pcb'
FPNAME = 'Jingdao_MMBTA42_nominal'

pcbnew.KIID.SeedGenerator(8102)
board = pcbnew.LoadBoard(PCB_IN)
by_name = {str(k):v for k,v in board.GetNetsByName().items()}

# Parse netlist mapping
netmap = {}
refs = {}
tree = ET.parse(XML_IN)
root = tree.getroot()
nets = root.find('nets')
for net in nets.findall('net'):
    name = net.get('name')
    for node in net.findall('node'):
        ref = node.get('ref')
        pin = node.get('pin')
        netmap[(ref, pin)] = name
        refs.setdefault(ref, set()).add(pin)

for ref in ['Q%d' % n for n in range(2, 32)]:
    old = board.FindFootprintByReference(ref)
    if old is None:
        raise SystemExit('missing ' + ref)
    pos = old.GetPosition()
    ang = old.GetOrientation()
    fp = pcbnew.FootprintLoad(PRETTY, FPNAME)
    if fp is None:
        raise SystemExit('FootprintLoad failed')
    fp.SetReference(ref)
    fp.SetValue('MMBTA42')
    fp.SetFPID(pcbnew.LIB_ID('Issue7', FPNAME))
    fp.SetPosition(pos)
    fp.SetOrientation(ang)
    board.Delete(old)
    board.Add(fp)
    fp.FixUuids()
    for pad in fp.Pads():
        pin = pad.GetNumber()
        name = netmap.get((ref, pin))
        if name is None:
            raise SystemExit('no net for %s.%s' % (ref, pin))
        net = by_name[name]
        if net is None:
            raise SystemExit('no net ' + name)
        pad.SetNet(net)

from tempfile import TemporaryDirectory
import shutil
with TemporaryDirectory() as tmp:
    dest=tmp+'/'+OUT
    if not pcbnew.SaveBoard(dest, board):
        raise OSError(OUT)
    shutil.copyfile(dest,OUT)
