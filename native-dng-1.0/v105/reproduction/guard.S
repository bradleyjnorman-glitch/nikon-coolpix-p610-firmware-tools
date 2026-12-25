ldr r0,[r10,#80]
cmn r0,#1
beq small
ldr ip,=0x21080
cmp r0,ip
bhs big
small:
mov r5,#0x10000
b 0x8165ee0c
big:
mov r5,#0x20000
b 0x8165ee0c
