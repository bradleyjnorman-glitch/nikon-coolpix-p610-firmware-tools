make_name:
    push {r4,lr}
    mov r0,#1
    mov r1,r10
    bl 0x28fa7c
    ldr r0,[r10]
    ldr r1,=0x4e435344
    cmp r0,r1
    bne name_bad
    ldrh r0,[r10,#4]
    sub r4,r0,#1
    ldr r2,=9998
    cmp r4,r2
    bhi name_bad
    ldr r0,=0x81447584
    ldr r0,[r0]
    cmp r0,r4
    bne name_bad
    /* No stock counter writes. Ordinary folder path only. */
    bl 0x290440
    cmp r0,#0
    bne name_bad
    ldr r0,=0x4353445c
    mov r1,#0x4e
    ldr r2,=0x4e442e30
    mov r3,#0x47
    add r12,r10,#64
    stmia r12,{r0-r3}
    add r1,r4,#1
    add r2,r10,#72
    mov r3,#4
name_digit:
    mov r0,#0
digit_sub:
    cmp r1,#10
    subhs r1,r1,#10
    addhs r0,r0,#1
    bhs digit_sub
    add r1,r1,#0x30
    strb r1,[r2],#-1
    mov r1,r0
    subs r3,r3,#1
    bne name_digit
    movs r0,#1
    pop {r4,pc}
name_bad:
    movs r0,#0
    pop {r4,pc}
