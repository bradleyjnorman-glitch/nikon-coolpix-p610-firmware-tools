    push {r4-r7,lr}
    mov r4,r10
    ldr r1,[r4,#4]
    cmp r1,#0
    beq done
    ldr r2,[r4]
    ldr r3,[r4,#8]
    cmp r3,#0
    beq done
    ldr r5,[r4,#12]
    cmp r5,#0
    beq done
    lsrs r6,r5,#16
    bne done
    ldr r6,[r4,#16]
    /* Focal nonzero already required before denominator can be committed. */
    movs r7,#186
    movs r4,#119
    lsls r4,r4,#2
    strh r4,[r0,r7]
    /* Apply optional wide-only opcode on confirmed 4.3 mm focal length. */
    cmp r6,#43
    bne no_warp
    movs r7,#151
    lsls r7,r7,#1
    movs r4,#88
    strh r4,[r0,r7]
    adds r7,#4
    movs r4,#140
    lsls r4,r4,#2
    strh r4,[r0,r7]
no_warp:
    ldr r7,=510
    strh r5,[r0,r7]
    adds r7,#22
    adds r0,r0,r7
    str r2,[r0]
    str r1,[r0,#4]
    str r3,[r0,#8]
    str r6,[r0,#16]
done:
    pop {r4-r7,pc}
    .align 2
    .ltorg
