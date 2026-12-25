push {r4-r10,lr}
subs r2,r2,#32
blo tail
loop:
ldmia r1!,{r3-r10}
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
eor r12,r7,r7,ror #16
bic r12,r12,#0x00ff0000
mov r7,r7,ror #8
eor r7,r7,r12,lsr #8
eor r12,r8,r8,ror #16
bic r12,r12,#0x00ff0000
mov r8,r8,ror #8
eor r8,r8,r12,lsr #8
eor r12,r9,r9,ror #16
bic r12,r12,#0x00ff0000
mov r9,r9,ror #8
eor r9,r9,r12,lsr #8
eor r12,r10,r10,ror #16
bic r12,r12,#0x00ff0000
mov r10,r10,ror #8
eor r10,r10,r12,lsr #8
stmia r0!,{r3-r10}
subs r2,r2,#32
bhs loop
tail:
adds r2,r2,#32
beq done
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
mov r2,#0
done:
pop {r4-r10,pc}
