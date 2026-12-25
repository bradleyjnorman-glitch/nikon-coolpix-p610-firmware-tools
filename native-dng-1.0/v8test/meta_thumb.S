    push {r4-r7,lr}
    sub sp,#4
    mov r7,r10
    movs r0,#0
    str r0,[r7,#4]
    ldr r4,=0x814128c4
    ldr r0,[r4,#0x50]
    ldr r5,=0x81542240
    ldr r1,[r5]
    subs r0,#1
    cmp r0,#3
    bhi done
    adds r1,#1
    bne done
    ldr r0,[r5,#0x50]
    cmp r0,#0
    beq done
    ldr r1,[r5,#0x54]
    cmp r1,#0
    beq done
    str r0,[r7,#8]
    str r1,[r7,#16]
gain:
    ldr r6,=0x13c
    ldr r0,[r4,r6]
    ldr r3,=0x14c77c
    blx r3
    ldr r3,=0x14e010
    blx r3
    str r0,[r7,#12]
    /* Nikon 15A478 selects the exposure source by mode. */
    ldr r0,[r4,#0x50]
    cmp r0,#4
    beq manual
    cmp r0,#1
    bne auto
    ldr r0,[r4,#0x74]
    adds r1,r0,#1
    bne check_c1
    ldr r1,=0x1dc
    ldr r0,[r4,r1]
    b shutter
check_c1:
    movs r1,#0xc1
    ldrb r1,[r4,r1]
    cmp r1,#1
    bne shutter
    b auto
manual:
    ldr r0,[r4,#0x74]
    b shutter
auto:
    /* Predict the stock 15A398 substitution (not the old blanket nonzero guard). */
    movs r1,#0xc8
    ldrb r1,[r4,r1]
    cmp r1,#5
    beq alternate
    ldr r1,=0x3ec
    ldrb r1,[r4,r1]
    cmp r1,#1
    bne ordinary
    ldr r1,=0x3c5
    ldrb r1,[r4,r1]
    cmp r1,#1
    beq alternate
ordinary:
    subs r6,#8
    ldr r0,[r4,r6]
    b shutter
alternate:
    ldr r1,=0x3f0
    ldr r0,[r4,r1]
shutter:
    cmp r0,#0
    ble done
    ldr r3,=0x154ab0
    blx r3
    cmp r0,#0
    bpl fast
    lsls r1,r0,#1
    lsrs r1,r1,#1
    movs r0,#10
    b out
fast:
    movs r1,#10
out:
    str r1,[r7]
    str r0,[r7,#4]
done:
    add sp,#4
    pop {r4-r7,pc}
    .align 2
    .ltorg
