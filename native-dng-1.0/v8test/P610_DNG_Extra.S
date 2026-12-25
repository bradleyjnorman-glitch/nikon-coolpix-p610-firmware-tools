header_helper:
    push {r4,lr}
    ldr r1,=0x6bf540
    movs r2,#162
    lsls r2,r2,#2
    adds r2,r0,r2
header_block:
    ldrb r3,[r1]
    adds r1,#1
    movs r4,#1
    lsls r4,r4,#8
    orrs r3,r4
header_byte:
    movs r4,#0
    lsrs r3,r3,#1
    bcc zero
    ldrb r4,[r1]
    adds r1,#1
zero:
    strb r4,[r0]
    adds r0,#1
    cmp r3,#1
    bne header_byte
    cmp r0,r2
    bne header_block
    movs r1,#94
    ldr r3,=0x63aa84
    blx r3
    pop {r4,pc}
    .align 2
    .ltorg
/* SPLIT */
buffer_helper:
    push {r4,lr}
    mov r4,r10
    mov r0,r4
    adds r0,#40
    movs r1,#1
    ldr r2,=0x10020
    ldr r3,=0x5d58
    blx r3
    cmp r0,#0
    bne fallback
    ldr r0,[r4,#40]
    adds r0,#31
    movs r1,#1
    lsls r1,r1,#16
    b align
fallback:
    movs r1,#0
    str r1,[r4,#40]
    movs r1,#1
    lsls r1,r1,#14
    subs r0,r4,r1
align:
    movs r2,#31
    bics r0,r2
    mov r2,r4
    lsrs r3,r1,#16
    bne ret
    mov r2,r0
ret:
    pop {r4,pc}
    .align 2
    .ltorg
