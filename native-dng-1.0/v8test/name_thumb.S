    push {r4,r5,r6,r7,lr}
    sub sp,#4
    mov r5,r10
    movs r0,#1
    movs r1,r5
    ldr r3,=0x28fa7c
    blx r3
    ldr r0,[r5]
    ldr r1,=0x4e435344
    cmp r0,r1
    bne bad
    ldrh r0,[r5,#4]
    subs r4,r0,#1
    ldr r2,=9998
    cmp r4,r2
    bhi bad
    ldr r0,=0x81447584
    ldr r0,[r0]
    cmp r0,r4
    bne bad
    ldr r3,=0x290440
    blx r3
    cmp r0,#0
    bne bad
    adds r4,#1
    str r4,[sp]
    adds r5,#64
    mov r0,r5
    movs r1,#32
    adr r2,path_format
    ldr r3,=0x8143ac34
    ldr r4,=0x6404f8
    blx r4
    cmp r0,#27
    bne bad
    movs r0,#1
    b end
bad:
    movs r0,#0
end:
    add sp,#4
    /* POP PC interworking on ARMv5T. MOVS final condition returned; ADD SP preserves flags. */
    pop {r4,r5,r6,r7,pc}
    .align 2
    .ltorg
    .align 2
path_format:
    .asciz "\\DCIM\\%.8s\\DSCN%04d.DNG"
    .align 2
