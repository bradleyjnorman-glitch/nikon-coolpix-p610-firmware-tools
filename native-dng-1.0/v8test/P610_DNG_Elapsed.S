/* Native timer writes ((seconds & 0x1fffff)*1000 + millisecond) to [r0].
 * Signed subtraction is safe within the single 2097152000 ms period.
 * r0 points to saved start time; index +24 is private scratch. */
elapsed:
    push {r4,lr}
    ldr r4,[r0]
    add r0,r10,#24
    bl 0x17d88
    ldr r0,[r10,#24]
    subs r0,r0,r4
    addmi r0,r0,#0x7d000000
    pop {r4,pc}
