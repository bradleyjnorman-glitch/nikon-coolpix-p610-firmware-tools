// P610 offline comprehensive export. No firmware writes.
//@category CameraFirmware
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.symbol.*;
import ghidra.util.task.TaskMonitor;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

public class ExportP610 extends GhidraScript {
    static final String EXPECTED = "f141215aa930ca07fd5146bc69e9cc8ae6580ec37165b12b8e3b2f48f693690b";
    static final int IMAGE_LEN = 7067486;
    static final String SCHEMA = "P610-export-v2";
    Path out, cache;
    List<Function> functions = new ArrayList<>();
    String sha;
    int workers;
    static String esc(Object v) {
        return v == null ? "" : v.toString().replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n");
    }
    static void row(BufferedWriter w, Object... v) throws IOException {
        for (int i=0;i<v.length;i++) { if (i>0) w.write('\t'); w.write(esc(v[i])); }
        w.newLine();
    }
    BufferedWriter writer(String name) throws IOException {
        return Files.newBufferedWriter(out.resolve(name), StandardCharsets.UTF_8);
    }
    static String hex(byte[] bytes) { return HexFormat.of().formatHex(bytes); }
    static String addr(Address a) { return a == null ? "" : a.toString(); }
    static void putAtomic(Path dst, String value) throws IOException {
        Path tmp=dst.resolveSibling(dst.getFileName()+".tmp");
        Files.writeString(tmp,value,StandardCharsets.UTF_8);
        try { Files.move(tmp,dst,StandardCopyOption.REPLACE_EXISTING,StandardCopyOption.ATOMIC_MOVE); }
        catch (AtomicMoveNotSupportedException e) { Files.move(tmp,dst,StandardCopyOption.REPLACE_EXISTING); }
    }
    Address stockBase() { return currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(0x2800L); }
    byte[] readImageAt(Address base) throws Exception {
        byte[] image=new byte[IMAGE_LEN];
        int offset=0;
        while(offset<image.length) {
            int n=currentProgram.getMemory().getBytes(base.add(offset),image,offset,Math.min(65536,image.length-offset));
            if(n<=0) throw new IOException("Missing image bytes at "+base.add(offset));
            offset+=n;
        }
        return image;
    }
    String imageHash(byte[] image) throws Exception {
        return hex(MessageDigest.getInstance("SHA-256").digest(image));
    }
    byte[] verifiedImage(boolean allowRebase) throws Exception {
        if (currentProgram==null) throw new IOException("No program open");
        if (!currentProgram.getLanguageID().toString().startsWith("ARM:LE:32")) throw new IOException("Unexpected language: "+currentProgram.getLanguageID());
        Address ghidraBase=currentProgram.getImageBase();
        Address target=stockBase();
        println("Ghidra image-base property: "+ghidraBase+"; expected actual ROM address: "+target);
        byte[] image=null; String diagnostic="";
        try {
            image=readImageAt(target);
            diagnostic=imageHash(image);
        } catch(Exception e) { diagnostic=e.toString(); }
        if(!EXPECTED.equals(diagnostic)) {
            println("Stock ROM not verified at "+target+": "+diagnostic);
            if(!allowRebase || ghidraBase.equals(target)) throw new IOException("Stock bytes not found at expected load address; "+diagnostic);
            byte[] atReported=readImageAt(ghidraBase);
            String observed=imageHash(atReported);
            if(!EXPECTED.equals(observed)) throw new IOException("Both expected ROM address and reported base failed verification. Reported-base SHA256: "+observed);
            println("Verified stock ROM mapped at "+ghidraBase+". Rebasing ONLY the private copied project to "+target);
            currentProgram.setImageBase(target,true);
            image=readImageAt(target);
            diagnostic=imageHash(image);
            if(!EXPECTED.equals(diagnostic)) throw new IOException("Post-rebase SHA256 mismatch: "+diagnostic);
            putAtomic(out.resolve("rebase_notice.txt"),"Stock ROM originally mapped at "+ghidraBase+"; copied project rebased to "+target+". Image SHA256 verified before and after. Previously derived references may require independent validation. Original project untouched.\n");
        }
        sha=diagnostic;
        if(image==null || !EXPECTED.equals(sha)) throw new IOException("Stock ROM validation failed");
        println("Verified exact stock P610 image at "+target+": "+sha+"; Ghidra image-base property "+currentProgram.getImageBase());
        return image;
    }
    @Override public void run() throws Exception {
        String[] args=getScriptArgs();
        if(args.length!=3) throw new IllegalArgumentException("Expected output directory, mode, worker count");
        out=Paths.get(args[0]); cache=out.resolveSibling("function-cache");
        workers=Math.max(1,Math.min(12,Integer.parseInt(args[2])));
        Files.createDirectories(out); Files.createDirectories(cache);
        byte[] image=verifiedImage(args[1].equals("analyze"));
        if(args[1].equals("analyze")) {
            int before=currentProgram.getFunctionManager().getFunctionCount();
            println("Reanalyzing copied project with existing enabled analyzers. Functions before: "+before);
            analyzeAll(currentProgram);
            monitor.checkCancelled();
            int after=currentProgram.getFunctionManager().getFunctionCount();
            verifiedImage(false);
            putAtomic(out.resolve("analysis_summary.txt"),"Functions before: "+before+"\nFunctions after: "+after+"\nAnalysis: analyzeAll using copied project's enabled analyzers\nStock SHA256: "+sha+"\n");
            println("Analysis finished: "+after+" functions");
            return;
        }
        if(!args[1].equals("export")) throw new IllegalArgumentException("Unknown mode "+args[1]);
        Files.deleteIfExists(out.resolve("EXPORT_COMPLETE.txt"));
        Files.write(out.resolve("stock_expanded.bin"),image);
        FunctionIterator fi=currentProgram.getFunctionManager().getFunctions(true);
        while(fi.hasNext()) { monitor.checkCancelled(); functions.add(fi.next()); }
        if(functions.isEmpty()) throw new IOException("No internal functions in project");
        println("Exporting "+functions.size()+" internal functions");
        String fingerprint=fingerprint();
        Path cacheId=cache.resolve("identity.txt");
        if(Files.exists(cacheId) && !Files.readString(cacheId).equals(fingerprint)) throw new IOException("Cache is from a different project analysis; preserve and rename function-cache before restarting");
        if(!Files.exists(cacheId)) putAtomic(cacheId,fingerprint);
        try(BufferedWriter w=writer("program_metadata.tsv")) {
            row(w,"field","value"); row(w,"schema",SCHEMA); row(w,"program",currentProgram.getName());
            row(w,"ghidra_image_base_property",currentProgram.getImageBase()); row(w,"stock_load_address",stockBase()); row(w,"language",currentProgram.getLanguageID());
            row(w,"compiler",currentProgram.getCompilerSpec().getCompilerSpecID());
            row(w,"stock_memory_sha256",sha); row(w,"original_import_sha256",currentProgram.getExecutableSHA256());
            row(w,"stock_length",IMAGE_LEN); row(w,"internal_functions",functions.size());
            row(w,"workers",workers); row(w,"java_max_heap_bytes",Runtime.getRuntime().maxMemory());
            row(w,"function_cache_identity",fingerprint);
        }
        exportMemory(); exportFunctions(); exportListing(); exportReferences(); exportSymbols(); scanStrings(image);
        decompilePass(false,workers,120);
        decompilePass(true,Math.min(4,workers),480);
        int failures=combine();
        putAtomic(out.resolve("EXPORT_COMPLETE.txt"),"Schema: "+SCHEMA+"\nSHA256: "+sha+"\nFunctions enumerated: "+functions.size()+"\nSuccessful C decompilations: "+(functions.size()-failures)+"\nFailed C decompilations: "+failures+"\nSee decompile_status.tsv, undefined_ranges.tsv and analysis log.\nThis is static analysis, not original source or a runtime trace.\n");
        println("EXPORT COMPLETE: "+functions.size()+" functions, "+failures+" failures");
    }
    String fingerprint() throws Exception {
        MessageDigest digest=MessageDigest.getInstance("SHA-256");
        digest.update((SCHEMA+sha+currentProgram.getLanguageID()+currentProgram.getCompilerSpec().getCompilerSpecID()).getBytes(StandardCharsets.UTF_8));
        for(Function f:functions) digest.update((f.getEntryPoint()+"|"+f.getName()+"|"+f.getBody()+"|"+f.getSignature()+"\n").getBytes(StandardCharsets.UTF_8));
        return hex(digest.digest());
    }
    void exportMemory() throws Exception {
        println("Exporting memory layout and initialized bytes");
        try(BufferedWriter w=writer("memory_blocks.tsv")) {
            row(w,"name","start","end","size","read","write","execute","initialized","mapped","type");
            for(MemoryBlock b:currentProgram.getMemory().getBlocks()) row(w,b.getName(),b.getStart(),b.getEnd(),b.getSize(),b.isRead(),b.isWrite(),b.isExecute(),b.isInitialized(),b.isMapped(),b.getType());
        }
        Path dir=out.resolve("memory"); Files.createDirectories(dir);
        try(BufferedWriter w=writer("initialized_ranges.tsv")) {
            row(w,"start","end","size","file"); int id=0;
            for(AddressRange range:currentProgram.getMemory().getAllInitializedAddressSet()) {
                monitor.checkCancelled(); String name=String.format("range_%04d.bin",id++);
                try(OutputStream os=new BufferedOutputStream(Files.newOutputStream(dir.resolve(name)))) {
                    long done=0; byte[] buf=new byte[65536];
                    while(done<range.getLength()) {
                        monitor.checkCancelled(); int size=(int)Math.min(buf.length,range.getLength()-done);
                        int n=currentProgram.getMemory().getBytes(range.getMinAddress().add(done),buf,0,size);
                        if(n<=0) throw new IOException("Cannot read initialized range "+range);
                        os.write(buf,0,n); done+=n;
                    }
                }
                row(w,range.getMinAddress(),range.getMaxAddress(),range.getLength(),"memory/"+name);
            }
        }
    }
    void exportFunctions() throws Exception {
        println("Exporting function index and body ranges");
        try(BufferedWriter w=writer("functions.tsv"); BufferedWriter r=writer("function_ranges.tsv"); BufferedWriter e=writer("external_functions.tsv")) {
            row(w,"entry","name","signature","body_bytes","thunk","calling_convention","comment");
            row(r,"entry","start","end"); row(e,"entry","name","signature");
            for(Function f:functions) {
                monitor.checkCancelled(); row(w,f.getEntryPoint(),f.getName(),f.getSignature(),f.getBody().getNumAddresses(),f.isThunk(),f.getCallingConventionName(),f.getComment());
                for(AddressRange range:f.getBody().getAddressRanges()) row(r,f.getEntryPoint(),range.getMinAddress(),range.getMaxAddress());
            }
            FunctionIterator ex=currentProgram.getFunctionManager().getExternalFunctions();
            while(ex.hasNext()){Function f=ex.next();row(e,f.getEntryPoint(),f.getName(),f.getSignature());}
        }
    }
    void exportListing() throws Exception {
        println("Exporting every recognized instruction, defined data item and coverage gaps");
        AddressSet covered=new AddressSet(); AddressSet instructionSet=new AddressSet(); AddressSet functionBodies=new AddressSet();
        for(Function f:functions) functionBodies.add(f.getBody());
        Listing listing=currentProgram.getListing();
        long n=0,dn=0;
        try(BufferedWriter w=writer("instructions.tsv"); BufferedWriter unresolved=writer("unresolved_calls.tsv")) {
            row(w,"address","bytes_hex","length","instruction","flow_type","flows","containing_function","eol_comment","plate_comment","pre_comment","post_comment","repeatable_comment");
            row(unresolved,"instruction_address","containing_function","instruction","flow_type");
            InstructionIterator it=listing.getInstructions(true);
            while(it.hasNext()) {
                if((n++%4096)==0) monitor.checkCancelled();
                Instruction ins=it.next(); Address a=ins.getAddress(); Function f=currentProgram.getFunctionManager().getFunctionContaining(a);
                StringBuilder flows=new StringBuilder(); for(Address flow:ins.getFlows()){if(flows.length()>0) flows.append(',');flows.append(flow);}
                String bytes; try{bytes=hex(ins.getBytes());}catch(Exception ex){bytes="ERROR:"+ex.getMessage();}
                row(w,a,bytes,ins.getLength(),ins.toString(),ins.getFlowType(),flows,f==null?"":f.getEntryPoint(),ins.getComment(CodeUnit.EOL_COMMENT),ins.getComment(CodeUnit.PLATE_COMMENT),ins.getComment(CodeUnit.PRE_COMMENT),ins.getComment(CodeUnit.POST_COMMENT),ins.getComment(CodeUnit.REPEATABLE_COMMENT));
                covered.add(ins.getMinAddress(),ins.getMaxAddress()); instructionSet.add(ins.getMinAddress(),ins.getMaxAddress());
                if(ins.getFlowType().isCall() && ins.getFlows().length==0) row(unresolved,a,f==null?"":f.getEntryPoint(),ins.toString(),ins.getFlowType());
            }
        }
        try(BufferedWriter w=writer("defined_data.tsv"); BufferedWriter s=writer("defined_strings.tsv")) {
            row(w,"address","length","data_type","representation","comment"); row(s,"address","length","type","string");
            DataIterator it=listing.getDefinedData(true);
            while(it.hasNext()) {
                if((dn++%4096)==0) monitor.checkCancelled(); Data d=it.next();
                String v; try{v=d.getDefaultValueRepresentation();}catch(Exception ex){v="ERROR:"+ex.getMessage();}
                row(w,d.getAddress(),d.getLength(),d.getDataType().getName(),v,d.getComment(CodeUnit.EOL_COMMENT));
                if(d.hasStringValue()) row(s,d.getAddress(),d.getLength(),d.getDataType().getName(),d.getValue());
                covered.add(d.getMinAddress(),d.getMaxAddress());
            }
        }
        AddressSetView initialized=currentProgram.getMemory().getAllInitializedAddressSet();
        AddressSet undef=new AddressSet(initialized).subtract(covered);
        AddressSet noFunction=instructionSet.subtract(functionBodies);
        dumpRanges("undefined_ranges.tsv",undef); dumpRanges("instructions_outside_functions.tsv",noFunction);
        try(BufferedWriter w=writer("coverage.tsv")) {
            row(w,"measure","count"); row(w,"recognized_instructions",n); row(w,"defined_data_items",dn); row(w,"initialized_bytes",initialized.getNumAddresses());
            row(w,"undefined_initialized_bytes",undef.getNumAddresses()); row(w,"instruction_bytes_outside_functions",noFunction.getNumAddresses());
        }
    }
    void dumpRanges(String name,AddressSetView set) throws IOException {
        try(BufferedWriter w=writer(name)) {row(w,"start","end","bytes");for(AddressRange r:set.getAddressRanges()) row(w,r.getMinAddress(),r.getMaxAddress(),r.getLength());}
    }
    void exportReferences() throws Exception {
        println("Exporting all stored cross-references and known calls");
        ReferenceManager rm=currentProgram.getReferenceManager();
        try(BufferedWriter w=writer("xrefs.tsv"); BufferedWriter c=writer("calls.tsv")) {
            row(w,"from","to","type","operand_index","source","primary"); row(c,"callsite","caller_entry","target_address","callee_entry","type");
            AddressIterator it=rm.getReferenceSourceIterator(currentProgram.getAddressFactory().getDefaultAddressSpace().getMinAddress(),true); long n=0;
            while(it.hasNext()) {
                if((n++%4096)==0) monitor.checkCancelled(); Address a=it.next();
                for(Reference r:rm.getReferencesFrom(a)) {
                    row(w,r.getFromAddress(),r.getToAddress(),r.getReferenceType(),r.getOperandIndex(),r.getSource(),r.isPrimary());
                    if(r.getReferenceType().isCall()) {
                        Function f=currentProgram.getFunctionManager().getFunctionContaining(a);
                        Function t=currentProgram.getFunctionManager().getFunctionAt(r.getToAddress());
                        if(t==null && r.getToAddress().isMemoryAddress()) t=currentProgram.getFunctionManager().getFunctionContaining(r.getToAddress());
                        row(c,a,f==null?"":f.getEntryPoint(),r.getToAddress(),t==null?"":t.getEntryPoint(),r.getReferenceType());
                    }
                }
            }
        }
    }
    void exportSymbols() throws Exception {
        println("Exporting symbol table");
        try(BufferedWriter w=writer("symbols.tsv")) {
            row(w,"address","name","type","source","primary");
            SymbolIterator it=currentProgram.getSymbolTable().getAllSymbols(true);long n=0;
            while(it.hasNext()){if((n++%4096)==0)monitor.checkCancelled();Symbol s=it.next();row(w,s.getAddress(),s.getName(),s.getSymbolType(),s.getSource(),s.isPrimary());}
        }
    }
    void scanStrings(byte[] raw) throws Exception {
        println("Scanning stock bytes for additional ASCII and UTF-16LE candidate strings");
        try(BufferedWriter w=writer("candidate_strings.tsv")) {
            row(w,"address","file_offset","encoding","characters","text");
            for(int width=1;width<=2;width++) for(int align=0;align<width;align++) {
                int i=align;
                while(i+width<=raw.length) {
                    int start=i; StringBuilder b=new StringBuilder();
                    while(i+width<=raw.length && (raw[i]&255)>=32 && (raw[i]&255)<=126 && (width==1 || raw[i+1]==0)) { b.append((char)(raw[i]&255));i+=width; }
                    if(b.length()>=5) row(w,stockBase().add(start),String.format("0x%X",start),width==1?"ASCII":"UTF16LE_ASCII_SUBSET",b.length(),b);
                    if(i==start) i+=width;
                }
            }
        }
    }
    Path cpath(Function f) {return cache.resolve(f.getEntryPoint().toString().replaceAll("[^a-zA-Z0-9_-]","_")+".c");}
    static String status(Path p) throws IOException {
        if(!Files.isRegularFile(p))return "MISSING";
        try(BufferedReader r=Files.newBufferedReader(p,StandardCharsets.UTF_8)){String line=r.readLine();return line!=null&&line.startsWith("// STATUS: ")?line.substring(11):"INVALID";}
    }
    static String oneLine(Object s){return String.valueOf(s).replace('\r',' ').replace('\n',' ');}
    void decompilePass(boolean retry,int threads,int timeout) throws Exception {
        List<Function> todo=new ArrayList<>();
        for(Function f:functions){String s=status(cpath(f));if(!s.equals("OK") && (!retry ? s.equals("MISSING")||s.equals("INVALID") : true))todo.add(f);}
        println((retry?"Retrying failures":"Decompiling")+": "+todo.size()+" functions, "+threads+" workers, "+timeout+"s per function");
        if(todo.isEmpty())return;
        ExecutorService pool=Executors.newFixedThreadPool(threads); AtomicInteger next=new AtomicInteger(), completed=new AtomicInteger(); List<Future<?>> futures=new ArrayList<>();
        try {
            for(int t=0;t<threads;t++)futures.add(pool.submit(()->{
                DecompInterface dec=new DecompInterface();
                try {
                    dec.toggleCCode(true);dec.toggleSyntaxTree(false);dec.setSimplificationStyle("decompile");
                    if(!dec.openProgram(currentProgram)) throw new IOException("Cannot initialize decompiler");
                    int index;
                    while((index=next.getAndIncrement())<todo.size()) {
                        if(Thread.currentThread().isInterrupted() || monitor.isCancelled())break;
                        Function f=todo.get(index); String resultStatus="ERROR",error="",code="";
                        try {
                            DecompileResults r=dec.decompileFunction(f,timeout,TaskMonitor.DUMMY);
                            if(r!=null) {
                                error=oneLine(r.getErrorMessage());
                                if(r.decompileCompleted()&&r.getDecompiledFunction()!=null) {code=r.getDecompiledFunction().getC();if(code!=null&&!code.isBlank())resultStatus="OK";}
                                else if(r.isTimedOut())resultStatus="TIMEOUT";
                            }else error="Null DecompileResults";
                        }catch(Exception ex){error=oneLine(ex);}
                        if(code==null)code="";
                        String body="// STATUS: "+resultStatus+"\n// Function: "+oneLine(f.getName())+" at "+f.getEntryPoint()+"\n// Decompiler message: "+error+"\n"+code+"\n";
                        putAtomic(cpath(f),body);
                        int done=completed.incrementAndGet();if(done%100==0||done==todo.size())System.out.println("P610 decompile: "+done+" / "+todo.size());
                    }
                }catch(Exception ex){throw new RuntimeException(ex);}finally{dec.dispose();}
            }));
            for(Future<?> f:futures)f.get();
        }finally{pool.shutdownNow();}
        monitor.checkCancelled();
    }
    int combine() throws Exception {
        int fails=0; println("Combining C export and auditing function status");
        try(BufferedWriter st=writer("decompile_status.tsv"); BufferedWriter ff=writer("decompile_failures.tsv"); BufferedWriter c=writer("P610_all_functions.c")) {
            row(st,"entry","name","status","message");row(ff,"entry","name","status","message");
            c.write("// Nikon COOLPIX P610 v1.3 — Ghidra decompiler pseudocode, not original C source.\n// Stock SHA256: "+sha+"\n// Base: 0x2800; total enumerated functions: "+functions.size()+"\n\n");
            for(Function f:functions){
                monitor.checkCancelled(); Path p=cpath(f);String s=status(p);String message="";
                if(s.equals("MISSING")||s.equals("INVALID"))throw new IOException("Missing/invalid function export: "+f.getEntryPoint());
                try(BufferedReader br=Files.newBufferedReader(p,StandardCharsets.UTF_8)){
                    String line=br.readLine();c.write(line);c.newLine();line=br.readLine();if(line!=null){c.write(line);c.newLine();}line=br.readLine();if(line!=null){message=line.replaceFirst("^// Decompiler message: ","");c.write(line);c.newLine();}
                    while((line=br.readLine())!=null){c.write(line);c.newLine();}
                }
                c.newLine();row(st,f.getEntryPoint(),f.getName(),s,message);if(!s.equals("OK")){fails++;row(ff,f.getEntryPoint(),f.getName(),s,message);}
            }
        }
        return fails;
    }
}
