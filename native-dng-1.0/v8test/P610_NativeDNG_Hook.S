/*
 * P610 v1.3 -- EXPERIMENTAL NATIVE DNG, NOT APPROVED FOR INSTALLATION.
 * A32 at candidate VA 0x00CC3A20, tested offline only.
 * Offline tests and candidate builder redirect stock 0x147E60 using B.
 * Assumptions: stock subroutine ABI, live capture stack and stock RTOS/FS
 * contracts, conditional pool/SD ownership. No hardware safety claim.
 */
hook:
    push {r0,r1}                   /* save acquisition result, preserve alignment */
    bl 0x144810                    /* displaced 147E60 */
    mov r0,r5                      /* displaced 147E64 */
    bl 0x147A94                    /* displaced 147E68 */
    push {r0-r12,lr}
    mrs r0,cpsr
    push {r0,r1}
    sub sp,sp,#96                  /* 64-byte header + 32-byte filename */
    mov r10,sp
    add r11,sp,#168                /* exact original stock SP */
    ldr r0,[r11,#0x12c]
    ldr r1,=0x2f5544
    cmp r0,r1
    bne done
    cmp r5,#0
    bne done
    ldr r0,[r11,#-8]
    cmp r0,#0
    bne done
    ldr r0,=0x8143abd8             /* stock image quality: 3=Fine; fail closed otherwise */
    ldr r0,[r0]
    cmp r0,#3
    bne done
    bl gate                       /* private helper returns Z=success */
    bne done
    blx LOCK_HELPER
    beq done
    mov r7,r1                      /* owner task ID returned by try109 */
    mov r0,#0x110
    bl 0x6e4
    cmp r0,#0
    bne give109
    bl gate                       /* private helper returns Z=success */
    bne give110
    /* Validate before creating any file. */
    blx SOURCE_HELPER
    bne give110
    ldr r6,[r10,#36]
    ldr r0,=0x8144758c
    ldr r0,[r0]
    ldr r1,=10000
    cmp r0,r1
    bhs give110
    ldr r0,=0x8143dafc
    ldr r0,[r0]
    cmp r0,#200
    bhs give110
    ldr r0,=0x81520543
    ldrb r0,[r0]
    cmp r0,#1
    beq give110
    ldr r0,=0x81447aac
    ldr r0,[r0]
    cmp r0,#2
    beq give110
    /* Fine only; marker existence or probe error still overrides. */
    ldr r0,=MARKER_ADDR
    bl PROBE_HELPER
    cmn r0,#4
    bne give110
    /* Predict ordinary JPEG name without mutating stock state. */
    blx NAME_HELPER
    beq give110
    /* Name guard: fresh, conditional on existing storage serialization. */
    add r0,r10,#64
    bl PROBE_HELPER
    cmn r0,#4
    bne give110
    bl gate                       /* private helper returns Z=success */
    bne give110
    blx SOURCE_HELPER
    bne give110
    ldr r0,[r10,#36]
    cmp r0,r6
    bne give110
    add r0,r10,#64
    mov r1,#0
    mov r2,#0
    bl 0x1c8a6c
    sub r1,r0,#1
    cmp r1,#10
    bhi give110
    mov r8,r0
    /* Allocate 64 KiB staging from nonblocking Nikon pool 1; fallback to original 16 KiB private stack. */
    blx META_HELPER
    blx BUFFER_HELPER
    str r0,[r10,#44]
    str r1,[r10,#48]
    mov sp,r2
    ldr r0,[r10,#44]
    blx HEADER_HELPER
    ldr r0,[r10,#44]
    blx FILL_HELPER
    mov r0,r8
    ldr r1,[r10,#44]
    mov r2,#1024
    mov r3,#0
    bl 0x1c9180
    cmp r0,#1024
    bne close_file
    ldr r9,=24067920
full_loop:
    bl check_source               /* Z=success */
    bne close_file
    mov r1,#0x40000000
    add r1,r1,r6,lsl #2
    ldr r2,=24067920
    sub r2,r2,r9
    add r1,r1,r2
    ldr r5,[r10,#48]
    cmp r9,r5
    movlo r5,r9
    mov r2,r5
    ldr r0,[r10,#44]
    /* ARMv5 word byte reversal, not ARMv6 REV. */
    bl SWAP_HELPER
    bl check_source               /* Z=success */
    bne close_file
    mov r0,r8
    ldr r1,[r10,#44]
    mov r2,r5
    mov r3,#0
    bl 0x1c9180
    cmp r0,r5
    bne close_file
    subs r9,r9,r5
    bne full_loop
close_file:
    mov sp,r10
    ldr r1,[r10,#40]
    cmp r1,#0
    beq close_normal
    mov r0,#1
    bl 0x5f28
close_normal:
    mov r0,r8
    mov r1,#0
    bl 0x1c8ef8
give110:
    mov r0,#0x110
    bl 0x728
give109:
    /* The stock give wrapper clears fields even on owner mismatch.
     * Do not corrupt another recorded owner if the assumed contract breaks.
     * Leaving an unresolved token is NOT a safe hardware recovery. */
    ldr r0,=0x815508f8
    ldr r1,[r0]
    cmp r1,r7
    bne done
    ldrb r1,[r0,#4]
    cmp r1,#1
    bne done
    ldr r0,=0x109
    bl 0x2a4120
done:
    add sp,sp,#96
    pop {r0,r1}
    msr cpsr_f,r0
    pop {r0-r12,lr}
    add sp,sp,#8
    b 0x147e6c

/* Both queue fields, current volume, selected volume and mounted device.
 * No waiting, and no claim that these guards establish exclusivity alone. */
gate:
    ldr r0,=0x8143a1fc
    ldr r0,[r0]
    cmp r0,#0
    ldreq r0,=0x8143e140
    ldrbeq r0,[r0]
    cmpeq r0,#0
    ldreq r0,=0x80d31400
    ldreq r0,[r0]
    cmpeq r0,#0xb
    ldreq r0,=0x8145fb74
    ldrsbeq r0,[r0]
    cmpeq r0,#0xb
    ldreq r0,=0x81546558
    ldreq r0,[r0,#0x5c4]
    bne gate_no
    cmn r0,#1
    beq gate_no
    ldr r0,=0x81403510
    ldmia r0,{r0,r1}
    cmp r0,#1
    cmpeq r1,#1
    bxeq lr
gate_no:
    mov r0,#0
    cmp r0,#1                     /* Z=0 for every rejected gate */
    bx lr

/* Adapt stock 2A3F98 bookkeeping. No recursive acquisition or timed retry.
 * Stock guard is 2081EC(13)/2081F8; actual scheduler semantics conditional. */
/* Rebuild header without reading unvalidated pointers. r10=header, r11=S.
 * Status 6 is new: derived stock parent stack chain does not match.
 * r4-r9 preserved (including first source & handle at caller).
 */
check_source:
    push {r3,lr}
    bl gate                       /* private helper returns Z=success */
    popne {r3,pc}
    blx SOURCE_HELPER
    ldreq r0,[r10,#36]
    cmpeq r0,r6
    moveq r0,#1
    movne r0,#0
    pop {r3,pc}
