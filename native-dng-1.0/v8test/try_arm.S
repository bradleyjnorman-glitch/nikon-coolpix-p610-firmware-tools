try109:
    push {r4-r8,lr}
    mov r7,#0                     /* return: acquired? */
    push {r7,r8}                  /* zeroed task output + alignment */
    mov r0,#13
    bl 0x2081ec
    mov r0,sp
    bl 0x4e00
    ldr r4,[sp]
    cmp r4,#0x2e
    cmpne r4,#0x57
    bne restore_guard
    ldr r5,=0x815508f8
    ldr r0,[r5]
    cmp r0,#0
    ldrbeq r0,[r5,#4]
    cmpeq r0,#0
    bne restore_guard
    ldr r6,=0x81550900
    add r6,r6,r4,lsl #2
    ldr r0,[r6]
    cmp r0,#0
    bne restore_guard
    mov r0,#1
    str r0,[r6]
    ldr r0,=0x109
    bl 0x6e4
    cmp r0,#0
    bne clear_waiter
    ldr r0,[r5]
    cmp r0,#0
    ldrbeq r0,[r5,#4]
    cmpeq r0,#0
    bne rollback_token
    ldr r0,[r6]
    cmp r0,#1
    bne rollback_token
    str r4,[r5]
    strb r0,[r5,#4]
    mov r7,r0
    b clear_waiter
rollback_token:
    ldr r0,=0x109
    bl 0x728                      /* token acquired by us, owner not changed by us */
clear_waiter:
    ldr r0,[r6]
    cmp r0,#1
    moveq r0,#0
    streq r0,[r6]
restore_guard:
    bl 0x2081f8
    movs r0,r7
    mov r1,r4                      /* task ID valid if r0==1 */
    add sp,sp,#8
    pop {r4-r8,pc}

