.data
.align 2

.text
.globl main
main:
    addiu $sp, $sp, -8
    sw $fp, 0($sp)
    sw $ra, 4($sp)
    move $fp, $sp
    jal fn_main
    nop
    li $v0, 10
    syscall
fn_score:
    addiu $sp, $sp, -8
    sw $fp, 0($sp)
    sw $ra, 4($sp)
    move $fp, $sp
    addiu $t0, $fp, 8
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 3
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    mult $t1, $t0
    mflo $t0
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 4
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 2
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    mult $t1, $t0
    mflo $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    subu $t0, $t1, $t0
    move $v0, $t0
    j L_return_1
    nop
    move $v0, $zero
L_return_1:
    move $sp, $fp
    lw $ra, 4($sp)
    lw $fp, 0($sp)
    addiu $sp, $sp, 8
    jr $ra
    nop
fn_main:
    addiu $sp, $sp, -8
    sw $fp, 0($sp)
    sw $ra, 4($sp)
    move $fp, $sp
    addiu $sp, $sp, -28
    addiu $t0, $fp, -20
    li $t1, 5
L_zero_array_3:
    sw $zero, 0($t0)
    addiu $t0, $t0, 4
    addiu $t1, $t1, -1
    bne $t1, $zero, L_zero_array_3
    nop
    addiu $t0, $fp, -24
    sw $zero, 0($t0)
    addiu $t0, $fp, -28
    sw $zero, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    addiu $t0, $fp, -24
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 2
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    subu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
L_loop_4:
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 3
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    slt $t0, $t1, $t0
    beq $t0, $zero, L_endloop_5
    nop
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    sll $t0, $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -20
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t0, $t1
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 6
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 4
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    subu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    jal fn_score
    nop
    addiu $sp, $sp, 4
    move $t0, $v0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    addiu $t0, $fp, -24
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 3
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 2
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    subu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    j L_loop_4
    nop
L_endloop_5:
    addiu $t0, $fp, -24
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
L_loop_6:
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 10
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 5
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    subu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    slt $t0, $t1, $t0
    beq $t0, $zero, L_endloop_7
    nop
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    sll $t0, $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -20
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t0, $t1
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 3
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 4
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    mult $t1, $t0
    mflo $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    slt $t0, $t1, $t0
    xori $t0, $t0, 1
    beq $t0, $zero, L_else_8
    nop
    addiu $t0, $fp, -28
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -28
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    sll $t0, $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -20
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t0, $t1
    lw $t0, 0($t0)
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 3
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    mult $t1, $t0
    mflo $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    j L_endif_9
    nop
L_else_8:
    addiu $t0, $fp, -28
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -28
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    sll $t0, $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -20
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t0, $t1
    lw $t0, 0($t0)
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
L_endif_9:
    addiu $t0, $fp, -24
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -24
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 1
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    j L_loop_6
    nop
L_endloop_7:
    li $t0, 1
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 1
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t1, $t0
    sll $t0, $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -20
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t0, $t1
    lw $t0, 0($t0)
    move $a0, $t0
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 2
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    mult $t1, $t0
    mflo $t0
    sll $t0, $t0, 2
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    addiu $t0, $fp, -20
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    addu $t0, $t0, $t1
    lw $t0, 0($t0)
    move $a0, $t0
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addiu $t0, $fp, -28
    lw $t0, 0($t0)
    move $a0, $t0
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $t0, 0
    move $v0, $t0
    j L_return_2
    nop
    move $v0, $zero
L_return_2:
    move $sp, $fp
    lw $ra, 4($sp)
    lw $fp, 0($sp)
    addiu $sp, $sp, 8
    jr $ra
    nop
