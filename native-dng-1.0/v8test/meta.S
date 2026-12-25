meta:
    push {r4-r6,lr}
    mov r0,#0
    str r0,[r10,#4]
    ldr r4,=0x814128c4
    ldr r0,[r4,#0x50]
    cmp r0,#3
    bne meta_done
    ldrb r0,[r4,#0xc8]
    cmp r0,#0
    ldrbeq r0,[r4,#0x3ec]
    cmpeq r0,#0
    bne meta_done
    ldr r0,=0x81542240
    ldr r0,[r0]
    cmn r0,#1
    beq meta_done
    ldr r5,=0x81407118
    ldr r5,[r5]
    cmp r5,#42
    bhi meta_done
    ldr r0,[r4,#0x144]
    mov r1,r5
    bl 0x943e0
    str r0,[r10,#8]
    mov r0,r5
    bl 0x946b0
    str r0,[r10,#16]
    ldr r0,[r4,#0x13c]
    bl 0x14c77c
    bl 0x14e010
    str r0,[r10,#12]
    ldr r0,[r4,#0x134]
    cmp r0,#0
    beq meta_done
    bl 0x154ab0
    tst r0,#0x80000000
    bicne r1,r0,#0x80000000
    movne r0,#10
    moveq r1,#10
    stmia r10,{r1} /* numerator */
    str r0,[r10,#4] /* denominator; success only nonzero */
meta_done:
    pop {r4-r6,pc}
    .ltorg
