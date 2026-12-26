// Writes the assembly of chosen functions, with raw bytes and the offset inside Porsche.exe.
// Arguments: <output_file> <item> [<item> ...]
//   item = a function address, e.g. 0042c210
//   item = data:<address>:<length in bytes>, e.g. data:005e8ae0:128   (hex dump with labels and reference counts)
//@category Export

import java.io.PrintWriter;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.mem.MemoryBlock;

public class DumpAsm extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) {
            throw new RuntimeException("Usage: DumpAsm.java <output_file> <address> [<address> ...]");
        }
        PrintWriter out = new PrintWriter(args[0], "UTF-8");
        try {
            for (int i = 1; i < args.length; i++) {
                if (args[i].startsWith("range:")) {
                    String[] p = args[i].split(":");
                    Address rs = toAddr(p[1]);
                    Address re = toAddr(p[2]);
                    out.println("; ==== range " + rs + " - " + re + " ====");
                    InstructionIterator rit = currentProgram.getListing().getInstructions(rs, true);
                    while (rit.hasNext()) {
                        Instruction ins = rit.next();
                        if (ins.getAddress().compareTo(re) > 0) break;
                        StringBuilder hex = new StringBuilder();
                        for (byte b : ins.getBytes()) hex.append(String.format("%02x ", b & 0xff));
                        out.println(ins.getAddress() + "  " + String.format("%-24s", hex) + ins.toString());
                    }
                    out.println();
                    continue;
                }
                if (args[i].startsWith("callers:")) {
                    Address target = toAddr(args[i].substring(8));
                    out.println("; ==== callers of " + target + " ====");
                    for (ghidra.program.model.symbol.Reference r : getReferencesTo(target)) {
                        Function cf = getFunctionContaining(r.getFromAddress());
                        out.println(r.getFromAddress() + "  " + r.getReferenceType() + "  in "
                                + (cf != null ? cf.getName() + " @ " + cf.getEntryPoint() : "(no function)"));
                    }
                    out.println();
                    continue;
                }
                if (args[i].startsWith("data:")) {
                    String[] p = args[i].split(":");
                    Address start = toAddr(p[1]);
                    int len = Integer.decode(p[2]);
                    out.println("; ==== data " + start + " +" + len + " ====");
                    for (int off = 0; off < len; off += 4) {
                        Address a = start.add(off);
                        String hex;
                        try {
                            byte[] b = new byte[4];
                            currentProgram.getMemory().getBytes(a, b);
                            hex = String.format("%02x %02x %02x %02x", b[0] & 0xff, b[1] & 0xff, b[2] & 0xff, b[3] & 0xff);
                        } catch (Exception e) {
                            hex = "(no bytes / uninitialised)";
                        }
                        Symbol sym = getSymbolAt(a);
                        int refs = getReferencesTo(a).length;
                        out.println(a + "  " + String.format("%-28s", hex) + "  refs=" + refs
                                + (sym != null ? "  " + sym.getName() : ""));
                    }
                    out.println();
                    continue;
                }
                Address a = toAddr(args[i]);
                Function f = getFunctionContaining(a);
                if (f == null) {
                    out.println("; no function at " + args[i]);
                    continue;
                }
                out.println("; ==== " + f.getName() + " @ " + f.getEntryPoint() + " ====");
                InstructionIterator it = currentProgram.getListing().getInstructions(f.getBody(), true);
                while (it.hasNext()) {
                    Instruction ins = it.next();
                    StringBuilder hex = new StringBuilder();
                    for (byte b : ins.getBytes()) {
                        hex.append(String.format("%02x ", b & 0xff));
                    }
                    String off = "?";
                    try {
                        Long fo = currentProgram.getMemory().getAddressSourceInfo(ins.getAddress()).getFileOffset();
                        if (fo != null && fo >= 0) {
                            off = String.format("%08x", fo);
                        }
                    } catch (Exception e) {
                        // leave "?"
                    }
                    out.println(ins.getAddress() + "  file+" + off + "  " + String.format("%-24s", hex) + ins.toString());
                }
                out.println();
            }
        } finally {
            out.close();
        }
        println("Wrote " + args[0]);
    }
}