/* EMULATOR ONLY. Addresses are experimental virtual addresses, not endorsed flash extents.
 * Parent local slots after final stock use, normal submode 0 only:
 * +0 eligible acquisition (0 or -1), +4 WB fresh, +8 RTC epoch,
 * +16..32 V8 exposure words, +52 early source, +56..68 actual WB gains.
 */
early:
    push {r0,r1}
    bl 0x144810
    mov r0,r5
    bl 0x147a94
    push {r0-r12,lr}
    mrs r0,cpsr
    push {r0,r1}
    add r11,sp,#72
    cmp r5,#0
    bne early_done
    ldr r0,[r11,#0x12c]
    ldr r1,=0x2f5544
    cmp r0,r1
    bne early_done
    mvn r0,#0
    str r0,[r11]
    str r0,[r11,#8]
    mov r0,#0
    str r0,[r11,#4]
    ldr r0,[r11,#-8]
    cmp r0,#0
    bne early_done
    ldr r0,=0x8143abd8
    ldr r0,[r0]
    cmp r0,#3
    bne early_done
    bl GATE_ADDR
    bne early_done
    add r10,r11,#16
    blx SOURCE_ADDR
    bne early_done
    /* Ordinary descriptor has no WB diagnostic copy destination. */
    ldr r0,[r4,#0x54]
    cmp r0,#0
    bne early_done
    blx META_ADDR
    /* RTC uses native lock 0x4f; do not call inside added SD locks. */
    bl 0x1fc6b4
    str r0,[r11,#8]
    mov r0,#0
    str r0,[r11]
early_done:
    pop {r0,r1}
    msr cpsr_f,r0
    pop {r0-r12,lr}
    add sp,sp,#8
    b 0x147e6c
    .ltorg
/* SPLIT */
wb:
    /* For other submodes/parents/rejected frames, execute untouched stock WB. */
    cmp r0,#0
    bne 0x1443d0
    ldr ip,[sp,#0x12c]
    ldr r2,=0x2f5544
    cmp ip,r2
    bne 0x1443d0
    ldr ip,[sp]
    cmp ip,#0
    bne 0x1443d0
    /* Relocated 1443d0 body, same physical acquisition and scalar/cache calls.
     * Fresh marker only on path which really writes the cache. 0x44 local frame.
     */
    str lr,[sp,#-4]!
    sub sp,sp,#0x40
    ldrb r2,[r1,#0x8f]
    cmp r2,#0
    bne wb_done
    add r2,sp,#0x2c
    bl 0x1442f4
    mov r2,#0x14
    add r1,sp,#0x2c
    add r0,sp,#0x18
    bl 0x63a80c
    mov r2,#0x14
    sub sp,sp,#0xc
    add r1,sp,#0x24
    mov r0,sp
    bl 0x63965c
    ldmia sp!,{r1,r2,r3}
    add r0,sp,#8
    bl 0x1966d4
    mov r0,#1
    str r0,[sp]
    add r0,sp,#8
    ldmia r0,{r0-r3}
    bl 0x1966ac
    /* Snapshot the exact computed local gains, not a later global cache. */
    add r0,sp,#8
    ldmia r0,{r0-r3}
    add ip,sp,#0x7c
    stmia ip,{r0-r3}
    mov r0,#1
    str r0,[sp,#0x48]
wb_done:
    mov r0,#0
    add sp,sp,#0x40
    ldr pc,[sp],#4
    .ltorg
/* SPLIT */
copy_exif:
    add r0,r11,#16
    ldmia r0,{r0-r3,ip}
    stmia r10,{r0-r3,ip}
    bx lr
/* SPLIT */
finish_header:
    push {r4-r8,lr}
    mov r4,r0
    blx FILL_ADDR
    /* WB: reciprocal native gains normalized to arithmetic mean of greens.
     * Reject zero/saturated/out-of-range and materially unequal greens.
     * Keep V8 fixed fallback for skipped/invalid WB, as before.
     */
    ldr r0,[r11,#4]
    cmp r0,#1
    bne date
    add r0,r11,#56
    ldmia r0,{r0-r3}
    cmp r0,#0
    cmpne r1,#0
    cmpne r2,#0
    cmpne r3,#0
    beq date
    ldr ip,=4095
    cmp r0,ip
    cmpls r1,ip
    cmpls r2,ip
    cmpls r3,ip
    bhi date
    subs ip,r1,r2
    rsbmi ip,ip,#0
    add r1,r1,r2
    cmp ip,r1,lsr #4
    bhi date
    ldr ip,=442
    add ip,r4,ip
    strh r1,[ip]
    mov r2,r0,lsl #1
    strh r2,[ip,#4]
    strh r1,[ip,#16]
    mov r2,r3,lsl #1
    strh r2,[ip,#20]
    mov r2,#0
    strh r2,[ip,#2]
    strh r2,[ip,#6]
    strh r2,[ip,#18]
    strh r2,[ip,#22]
date:
    ldr r0,[r11,#8]
    ldr r1,=946684800
    cmp r0,r1
    blo hdr_done
    cmp r0,#0x80000000
    bhs hdr_done
    sub sp,sp,#32
    mov r1,sp
    bl 0x203738
    /* 6 uint16 calendar values; native snprintf stack args are y,m,d,h,m,s. */
    add r5,sp,#24
    ldrh r3,[sp]
    ldrh r0,[sp,#2]
    ldrh r1,[sp,#4]
    ldrh r2,[sp,#6]
    ldrh r6,[sp,#8]
    ldrh r7,[sp,#10]
    stmia sp,{r0-r2,r6,r7}
    add r0,r4,#736
    mov r1,#20
    adr r2,date_fmt
    bl 0x6404f8
    cmp r0,#19
    add sp,sp,#32
    bne hdr_done
    /* Rebuild EXIF IFD at 648; prior rational values remain at 532..555. */
    add r5,r4,#648
    ldrh r6,[r4,#186]
    cmp r6,#476
    bne date_only
    /* original IFD: first three entries then focal; insert date before focal */
    mov r0,#5
    strh r0,[r5]
    add r0,r5,#2
    add r1,r4,#476
    add r1,r1,#2
    mov r2,#36
    bl 0x642ee0
    add r0,r5,#50
    add r1,r4,#476
    add r1,r1,#38
    mov r2,#12
    bl 0x642ee0
    add r5,r5,#38
    b put_date
date_only:
    mov r0,#1
    strh r0,[r5],#2
put_date:
    ldr r0,=0x9003
    strh r0,[r5]
    mov r0,#2
    strh r0,[r5,#2]
    mov r0,#20
    strh r0,[r5,#4]
    mov r0,#736
    strh r0,[r5,#8]
    /* next-IFD already zero from V8 header buffer initialization. */
    mov r0,#648
    strh r0,[r4,#186]
hdr_done:
    pop {r4-r8,pc}
date_fmt:
    .asciz "%04d:%02d:%02d %02d:%02d:%02d"
    .align 2
    .ltorg
