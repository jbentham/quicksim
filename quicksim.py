# Calculate DC steady-state of resistive network
#
# v0.35 JPB 29/6/26  Tidied up quicksim

import numpy as np

MAX_RES = 1e8

# Class to house part data
class Part(object):
    def __init__(self, name, nodenames, res=0.0, posn=None):
        self.name, self.nodenames = name, nodenames
        self.res, self.posn, self.typ = res, posn, None

# Subclass for a resistor
class Res(Part):
    def __init__(self, name, nodenames, res=0.0, posn=None):
        super(Res, self).__init__(name, nodenames, res, posn)
        self.typ = "Res"

# Class for a node
class Node():
    maxnum = 0
    def __init__(self, name, volts=0.0):
        self.name, self.volts = name, volts
        self.conductance = 0.0
        self.parts = []
        self.num = Node.maxnum
        self.checked = False
        Node.maxnum += 1

# Class for whole circuit
class Circuit(object):
    def __init__(self, parts, supply, grounds=["GND"], powers=["PWR"]):
        self.parts = {}
        for part in parts:
            if part.name in self.parts:
                print("Duplicate part: %s" % part.name)
                break
            self.parts[part.name] = part
        self.supply, self.grounds, self.powers = supply, grounds, powers

    # Set power supply nodes
    def set_powers(self, powers):
        self.powers = powers

    # Get nodes from parts, calculate node conductance
    def get_nodes(self):
        nodes = {}
        Node.maxnum = 0
        for part in self.parts.values():
            for nodename in part.nodenames:
                if nodename not in nodes:
                    node = Node(nodename)
                    nodes[node.name] = node
                else:
                    node = nodes[nodename]
                if part.res > 0:
                    node.conductance += 1.0 / part.res
                node.parts.append(part)
        self.nodes = dict(sorted(nodes.items()))

    # Return list of floating nodes
    def check_nodes(self):
        fails = []
        for nodename in self.nodes:
            self.nodes[nodename].checked = False
        for nodename in self.grounds:
            self.mark_nodes(self.nodes[nodename])
        for node in self.nodes.values():
            if not node.checked:
                fails.append(node.name)
        return " ".join(fails)

    # Check for floating nodes, given starting node
    def mark_nodes(self, node):
        node.checked = True
        for part in node.parts:
            for nodename in part.nodenames:
                if not self.nodes[nodename].checked:
                    self.mark_nodes(self.nodes[nodename])

    # Return voltage of a node
    def get_node_voltage(self, node):
        return node.volts

    # Return current flowing though a part
    def get_part_curr(self, part):
        if len(part.nodenames) == 2:
            n0, n1 = part.nodenames[0], part.nodenames[1]
            dv = abs(self.nodes[n0].volts - self.nodes[n1].volts)
        return 0 if part.res == 0 else dv / part.res

    # List parts and their nodes
    def list_parts(self):
        s = ""
        for part in self.parts.values():
            s += "Part %s (nodes " % part.name
            s += " ".join([nodename for nodename in part.nodenames]) + ")"
            s += " res %5.3f\n" % part.res
        return s

    # List nodes and their parts
    def list_nodes(self):
        s = ""
        for node in self.nodes.values():
            s += "Node %-3s (parts " % node.name
            s += " ".join([part.name for part in node.parts]) + ")"
            s += " par_res %5.3f\n" % (1/node.conductance if node.conductance else 0)
        return s

    # List node voltages
    def list_voltages(self):
        return "\n".join([("Node %3s: %7.3fV") % (node.name, node.volts)
                          for node in self.nodes.values() if node.name not in self.grounds])

    # Do simulation, update voltage of nodes
    def simulate(self):
        n = len(self.nodes)
        array  = np.zeros([n, n])
        vector = np.zeros(n)
        for node in self.nodes.values():
            array[node.num][node.num] = -1
            for part in node.parts:
                if not (set(self.grounds) & set(part.nodenames)):
                    for nodename in part.nodenames:
                        nextnode = self.nodes[nodename]
                        if node.name in self.powers:
                            vector[node.num] = -self.supply
                        elif node.name != nextnode.name and part.res <= MAX_RES:
                            val = 1.0/(node.conductance * part.res)
                            array[node.num][nextnode.num] = val
        voltages = np.linalg.solve(array, vector)
        for node in self.nodes.values():
            node.volts = voltages[node.num]

if __name__ == '__main__':

    # PWR     a      b      c
    #  |--R1--|--R3--|--R5--|
    #         |      |      |
    #         R2     R4     R6
    # GND     |      |      |
    #  |------|------|------|
    
    SUPPLY  = 100
    GROUNDS = ["GND"]
    POWERS  = ["PWR"]

    parts = (
        Res("R1",   ['PWR', 'a'], 110.0),
        Res("R2",   ['a', 'GND'], 120.0),
        Res("R3",   ['a',   'b'], 130.0),
        Res("R4",   ['b', 'GND'], 140.0),
        Res("R5",   ['b',   'c'], 150.0),
        Res("R6",   ['c', 'GND'], 160.0))
    
    cct = Circuit(parts, SUPPLY, GROUNDS, POWERS)
    cct.get_nodes()
    fails = cct.check_nodes()
    if fails:
        print("\nFloating nodes: " + fails)
    else:
        cct.simulate()
        print("Parts\n" + cct.list_parts())
        print("Nodes\n" + cct.list_nodes())
        print("Voltages\n" + cct.list_voltages())

# EOF