// Exports every function in the program as decompiled C, in chunked files,
// plus an index.csv listing every function.
// Arguments: <output_dir> <functions_per_chunk>
//@category Export

import java.io.BufferedWriter;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.symbol.ReferenceManager;

public class ExportDecompiled extends GhidraScript {

    private static BufferedWriter open(File f) throws Exception {
        return new BufferedWriter(new OutputStreamWriter(new FileOutputStream(f), StandardCharsets.UTF_8));
    }

    private static String csv(String s) {
        return "\"" + s.replace("\"", "\"\"") + "\"";
    }

    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        String outPath = args.length > 0 ? args[0]
                : System.getProperty("user.home") + File.separator + "pu_export";
        int chunkSize = args.length > 1 ? Integer.parseInt(args[1]) : 100;
        if (chunkSize < 1) {
            chunkSize = 100;
        }

        File outDir = new File(outPath);
        if (!outDir.isDirectory() && !outDir.mkdirs()) {
            throw new RuntimeException("Could not create output folder: " + outPath);
        }

        FunctionManager funcMgr = currentProgram.getFunctionManager();
        ReferenceManager refMgr = currentProgram.getReferenceManager();
        int total = funcMgr.getFunctionCount();
        println("Exporting up to " + total + " functions to " + outPath);

        DecompInterface ifc = new DecompInterface();
        if (!ifc.openProgram(currentProgram)) {
            throw new RuntimeException("Decompiler could not open program: " + ifc.getLastMessage());
        }

        BufferedWriter index = open(new File(outDir, "index.csv"));
        index.write("chunk,address,name,size_bytes,ref_count\n");

        BufferedWriter chunk = null;
        int chunkNo = 0;
        int done = 0;
        int failed = 0;

        try {
            FunctionIterator it = funcMgr.getFunctions(true);
            while (it.hasNext()) {
                monitor.checkCancelled();
                Function func = it.next();
                if (func.isExternal()) {
                    continue;
                }

                if (done % chunkSize == 0) {
                    if (chunk != null) {
                        chunk.close();
                    }
                    chunkNo++;
                    chunk = open(new File(outDir, String.format("chunk_%04d.c", chunkNo)));
                }

                Address entry = func.getEntryPoint();
                String name = func.getName();
                long size = func.getBody().getNumAddresses();
                int refs = refMgr.getReferenceCountTo(entry);

                index.write(chunkNo + "," + entry + "," + csv(name) + "," + size + "," + refs + "\n");

                chunk.write("// ==== " + name + " @ " + entry + " (size " + size + " bytes, refs " + refs + ") ====\n");
                DecompileResults res = ifc.decompileFunction(func, 60, monitor);
                if (res != null && res.decompileCompleted()) {
                    chunk.write(res.getDecompiledFunction().getC());
                } else {
                    failed++;
                    String why = (res == null) ? "no result" : res.getErrorMessage();
                    chunk.write("// DECOMPILE FAILED: " + why + "\n");
                }
                chunk.write("\n\n");

                done++;
                if (done % 200 == 0) {
                    println("Progress: " + done + " / " + total);
                }
            }
        } finally {
            if (chunk != null) {
                chunk.close();
            }
            index.close();
            ifc.dispose();
        }

        println("Done. " + done + " functions, " + chunkNo + " chunks written, "
                + failed + " functions failed to decompile.");
    }
}
