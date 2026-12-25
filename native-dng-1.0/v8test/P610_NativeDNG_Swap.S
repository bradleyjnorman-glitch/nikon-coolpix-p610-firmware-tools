/* ARM926 A32. Positive multiple-of-16 byte count, word-aligned source,
 * 32-byte-aligned private destination. Caller lengths 65536, 16384
 * and final remainder (all divisible by 16). Preserve r4-r6 and LR. */
swap_words:
    push {r4-r6,lr}
burst_loop:
    ldmia r1!,{r3-r6}
    eor r12,r3,r3,ror #16
    bic r12,r12,#0x00ff0000
    mov r3,r3,ror #8
    eor r3,r3,r12,lsr #8
    eor r12,r4,r4,ror #16
    bic r12,r12,#0x00ff0000
    mov r4,r4,ror #8
    eor r4,r4,r12,lsr #8
    eor r12,r5,r5,ror #16
    bic r12,r12,#0x00ff0000
    mov r5,r5,ror #8
    eor r5,r5,r12,lsr #8
    eor r12,r6,r6,ror #16
    bic r12,r12,#0x00ff0000
    mov r6,r6,ror #8
    eor r6,r6,r12,lsr #8
    stmia r0!,{r3-r6}
    subs r2,r2,#16
    bne burst_loop
    pop {r4-r6,pc}
