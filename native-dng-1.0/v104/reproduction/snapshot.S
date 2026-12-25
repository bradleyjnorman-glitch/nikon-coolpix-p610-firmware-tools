
push {r4-r9,lr}
mrs r9,cpsr
orr r0,r9,#0xc0
msr cpsr_c,r0
ldr r0,=0x81402900
ldr r1,[r0,#0x10]
ldr r2,=5960
cmp r1,r2
bne fail
ldr r3,[r0,#8]
ldr r4,=0x81662440
cmp r3,r4
bne fail
ldr r3,[r0,#12]
ldr r4,=0x8171c840
cmp r3,r4
bne fail
ldr r0,[r0,#0x14]
cmp r0,r1
bhi fail
sub r1,r1,r0
add r0,r0,r0,lsl #2
add r3,r3,r0,lsl #2
mov r4,#0
mov r5,#0
mov r6,#512
loop:
cmp r1,#0
beq success
subs r6,r6,#1
bmi fail
ldrh r0,[r3,#8]
cmp r0,#2
moveq r2,#1
beq advance
cmp r0,#1
cmpne r0,#3
bne fail
ldr r2,[r3,#16]
cmp r2,#0
beq fail
cmp r2,r1
bhi fail
cmp r0,#1
bne advance
add r4,r4,r2
cmp r2,r5
movhi r5,r2
advance:
sub r1,r1,r2
add r2,r2,r2,lsl #2
add r3,r3,r2,lsl #2
b loop
success:
mov r4,r4,lsl #7
mov r5,r5,lsl #7
b done
fail:
mvn r4,#0
mvn r5,#0
done:
msr cpsr_c,r9
str r4,[r10,#80]
str r5,[r10,#84]
pop {r4-r9,lr}
push {r4-r6,lr}
b 0x8165ee04
