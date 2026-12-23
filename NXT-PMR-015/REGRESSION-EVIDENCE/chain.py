def gap(path):
    import json
    from insulation import shape
    copper = json.loads(path.read_text())['PWR']['copper']
    q = next(x for x in copper if x[0] == 'Q2.2')
    r = next(x for x in copper if x[0] == 'R25.1')
    return shape(q).distance(shape(r)) - q[-1] - r[-1]


def ready(path):
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    required = {
        '/ARMED': {('R11', '1'), ('U14', '2'), ('U15', '6'), ('U20', '2'), ('U3', '7'), ('U7', '5')},
        '/ARM_EDGE': {('U6', '4'), ('U7', '1')},
        '/BOOST_UVLO': {('Q1', '3'), ('Q5', '3'), ('R20', '2'), ('R21', '1'), ('U12', '12')},
        '/BUS_OK': {('R41', '1'), ('U13', '1'), ('U14', '1')},
        '/HV_READY': {('J3', '5'), ('U14', '4')},
        '/OV2_N': {('R61', '2'), ('U22', '6'), ('U27', '2')},
    }
    nets = {}
    for net in root.iter('net'):
        name = net.get('name')
        if name in required:
            nodes = [(n.get('ref'), n.get('pin')) for n in net.findall('node')]
            nets[name] = nodes
    for name, need in required.items():
        if name not in nets:
            raise AssertionError('missing net: ' + name)
        have = set(nets[name])
        missing = need - have
        if missing:
            raise AssertionError('net %s missing nodes: %s' % (name, sorted(missing)))
    return {name: nets[name] for name in required}