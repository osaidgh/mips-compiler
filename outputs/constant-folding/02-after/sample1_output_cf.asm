.data
.align 2
g_width: .word 0
g_height: .word 0
g_area: .word 0
g_border: .word 0

.text
.globl main
main:
    addiu $sp, $sp, -8
    sw $fp, 0($sp)
    sw $ra, 4($sp)
    move $fp, $sp
    la $t0, g_width
    sw $zero, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 50
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    la $t0, g_height
    sw $zero, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 60
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    la $t0, g_area
    sw $zero, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    la $t0, g_width
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    la $t0, g_height
    lw $t0, 0($t0)
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    mult $t1, $t0
    mflo $t0
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    la $t0, g_border
    sw $zero, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    li $t0, 12
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    sw $t0, 0($t1)
    la $t0, g_width
    lw $t0, 0($t0)
    move $a0, $t0
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    la $t0, g_height
    lw $t0, 0($t0)
    move $a0, $t0
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    la $t0, g_area
    lw $t0, 0($t0)
    move $a0, $t0
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    la $t0, g_area
    lw $t0, 0($t0)
    addiu $sp, $sp, -4
    sw $t0, 0($sp)
    la $t0, g_border
    lw $t0, 0($t0)
    lw $t1, 0($sp)
    addiu $sp, $sp, 4
    subu $t0, $t1, $t0
    move $a0, $t0
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall
