import argparse

from gem5.utils.requires import requires
from gem5.isas import ISA

requires(isa_required=ISA.X86)
from gem5.components.boards.simple_board import SimpleBoard
from gem5.components.cachehierarchies.classic.no_cache import NoCache
from gem5.components.memory.single_channel import SingleChannelDDR3_1600
from gem5.components.processors.cpu_types import CPUTypes
from gem5.components.processors.simple_processor import SimpleProcessor
from gem5.simulate.simulator import Simulator
from gem5.resources.resource import FileResource

from gem5.utils.requires import requires
from gem5.isas import ISA

from gem5.components.boards.simple_board import SimpleBoard
from gem5.components.cachehierarchies.classic.no_cache import NoCache
from gem5.components.memory.single_channel import SingleChannelDDR3_1600
from gem5.components.processors.cpu_types import CPUTypes
from gem5.components.processors.simple_processor import SimpleProcessor
from gem5.simulate.simulator import Simulator
from gem5.resources.resource import FileResource
from gem5.components.memory.single_channel import SingleChannelDDR4_2400

BIN_PATH = "matrix"
MATRIX_DIMENSIONS = 100
MEMORY_TYPES = {
    "DDR3_1600": SingleChannelDDR3_1600,
    "DDR4_2400": SingleChannelDDR4_2400
}
CPU_CHOICES = {"ATOMIC": CPUTypes.ATOMIC, "TIMING": CPUTypes.TIMING, "O3": CPUTypes.O3}


def main():
    parser = argparse.ArgumentParser(description="Run matrix multiply in gem5 (x86 SE)")
    parser.add_argument("--freq", dest="freq", default="1GHz",
                        help="CPU frequency string")
    parser.add_argument("--cpu", dest="cpu", choices=CPU_CHOICES.keys(), default="ATOMIC",
                        help="CPU type: ATOMIC | TIMING | O3")
    parser.add_argument("--mem-size", dest="mem_size", default="1GiB", help='Memory size')
    parser.add_argument("--mem-type", dest="mem_type", default="DDR3_1600",help='DDR3_1600 | DDR4_2400')
    args = parser.parse_args()

    processor = SimpleProcessor(cpu_type=CPU_CHOICES[args.cpu], num_cores=1, isa=ISA.X86)
    # memory = SingleChannelDDR3_1600(size=args.mem_size)
    memory = MEMORY_TYPES[args.mem_type](size=args.mem_size)
    cache = NoCache()
    board = SimpleBoard(clk_freq=args.freq, processor=processor, memory=memory, cache_hierarchy=cache)

    binary = FileResource(BIN_PATH)
    board.set_se_binary_workload(binary, arguments=[str(MATRIX_DIMENSIONS)])

    sim = Simulator(board=board)
    sim.run()


main()
