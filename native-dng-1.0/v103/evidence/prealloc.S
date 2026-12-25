
mov r9,#1
push {r1,lr}
mov r1,#0
str r1,[sp]
mov r0,r8
ldr r2,=24068944
mov r3,r1
ldr ip,=0x1c94cc
blx ip
cmp r0,#1
bne done
mov r0,r8
mov r1,#0
mov r2,r1
mov r3,r1
ldr ip,=0x1c94cc
blx ip
cmp r0,#1
done:
pop {r1,lr}
ldrne pc,=0xcc3c00
ldr r0,[r10,#44]
bx lr
