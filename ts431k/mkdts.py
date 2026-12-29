#!/usr/bin/python3 -I
# mkdts.py: a device tree for the "virt" machine of QEMU that the kernel of
# QNAP for the Alpine SoC understands.  Its only PCI hosts are those of the SoC.
# The internal one is a plain ECAM for bus 0, but the driver does not look at
# interrupt-map: Linux takes the number of the interrupt from the register
# "interrupt line" of each device, which run.sh writes.  The node "intx" comes
# first, so that the four interrupts of the bus are always 20 to 23.
# The serial ports of the SoC are 16550s, and the kernel writes to the second one
# without looking.  Here they are PCI cards, with the I/O ports that run.sh gives
# them.
import sys

cpus = int(sys.argv[1]) if len(sys.argv) > 1 else 1
print("""/dts-v1/;
/ {
	#address-cells = <2>;
	#size-cells = <2>;
	interrupt-parent = <&gic>;
	model = "QNAP on the virt machine of QEMU";
	compatible = "linux,dummy-virt";
	chosen {  };
	memory { device_type = "memory"; reg = <0 0x40000000 0 0x40000000>; };
	cpus {
		#address-cells = <1>;
		#size-cells = <0>;
%s	};
	timer {
		compatible = "arm,cortex-a15-timer", "arm,armv7-timer";
		interrupts = <1 13 0xf08 1 14 0xf08 1 11 0xf08 1 10 0xf08>;
	};
	gic: intc@8000000 {
		compatible = "arm,cortex-a15-gic";
		#interrupt-cells = <3>;
		#address-cells = <0>;
		interrupt-controller;
		reg = <0 0x8000000 0 0x10000 0 0x8010000 0 0x10000>;
	};
	clk: clk {
		compatible = "fixed-clock";
		#clock-cells = <0>;
		clock-frequency = <24000000>;
	};
	intx {
		compatible = "qemu,intx";
		interrupts = <0 3 4 0 4 4 0 5 4 0 6 4>;
	};
	ttyS0: serial@3eff1000 {
		compatible = "ns16550a";
		reg = <0 0x3eff1000 0 8>;
		clock-frequency = <1843200>;
		interrupts = <0 4 4>;
	};
	ttyS1: serial@3eff1008 {
		compatible = "ns16550a";
		reg = <0 0x3eff1008 0 8>;
		clock-frequency = <1843200>;
		interrupts = <0 5 4>;
	};
	uart0@9000000 {
		compatible = "arm,pl011", "arm,primecell";
		reg = <0 0x9000000 0 0x1000>;
		interrupts = <0 1 4>;
		clocks = <&clk &clk>;
		clock-names = "uartclk", "apb_pclk";
	};
	gpio0@9030000 {
		compatible = "arm,pl061", "arm,primecell";
		reg = <0 0x9030000 0 0x1000>;
		#gpio-cells = <2>;
		gpio-controller;
		interrupts = <0 7 4>;
		clocks = <&clk>;
		clock-names = "apb_pclk";
		baseidx = <0>;
	};
	pcie-internal {
		compatible = "annapurna-labs,alpine-internal-pcie";
		device_type = "pci";
		#size-cells = <2>;
		#address-cells = <3>;
		reg = <0 0x3f000000 0 0x100000>;
		reg-names = "ecam";
		linux,pci-domain = <0>;
		ranges = <0x00000000 0 0x3f000000 0 0x3f000000 0 0x100000
			  0x02000000 0 0x10000000 0 0x10000000 0 0x2eff0000>;
		bus-range = <0 0>;
		dma-coherent;
	};
};""" % ("".join("""\t\tcpu@%d {
			compatible = "arm,cortex-a15";
			device_type = "cpu";
			reg = <%d>;
		};
""" % (i, i) for i in range(cpus)),))
