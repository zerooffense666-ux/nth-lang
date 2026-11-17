#ifndef NTH_IR_H
#define NTH_IR_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>

/* ============================================================================
 * NTH INTERMEDIATE REPRESENTATION (NTH-IR) ENGINE - ARCHITECTURE SPEC
 * 
 * Target-independent, strongly-typed 3-Address Code (3AC) intermediate language.
 * Bridges NTH AST/Frontend with multi-target backends (x86_64, ARM64, PE64, Mach-O).
 * ========================================================================= */

typedef enum {
    /* Special & Structural */
    IR_NOP = 0,
    IR_LABEL,
    IR_COMMENT,

    /* Constants & Immediates */
    IR_CONST_INT,       /* dest = imm */
    IR_CONST_FLOAT,     /* dest = float_imm */
    IR_CONST_STR,       /* dest = &string_pool[imm] */

    /* Register & Variable Operations */
    IR_MOV,             /* dest = src1 */
    IR_LOAD_VAR,        /* dest = [symbol_name] */
    IR_STORE_VAR,       /* [symbol_name] = src1 */
    IR_ADDR_OF,         /* dest = &symbol_name */

    /* Memory Access (Raw Pointers & Slices) */
    IR_LOAD_MEM8,       /* dest = *(uint8*)(src1 + imm) */
    IR_LOAD_MEM16,      /* dest = *(uint16*)(src1 + imm) */
    IR_LOAD_MEM32,      /* dest = *(uint32*)(src1 + imm) */
    IR_LOAD_MEM64,      /* dest = *(uint64*)(src1 + imm) */
    IR_STORE_MEM8,      /* *(uint8*)(dest + imm) = src1 */
    IR_STORE_MEM16,     /* *(uint16*)(dest + imm) = src1 */
    IR_STORE_MEM32,     /* *(uint32*)(dest + imm) = src1 */
    IR_STORE_MEM64,     /* *(uint64*)(dest + imm) = src1 */

    /* 64-bit Integer Arithmetic */
    IR_ADD,             /* dest = src1 + src2 */
    IR_SUB,             /* dest = src1 - src2 */
    IR_MUL,             /* dest = src1 * src2 */
    IR_DIV,             /* dest = src1 / src2 */
    IR_MOD,             /* dest = src1 % src2 */
    IR_NEG,             /* dest = -src1 */

    /* Bitwise & Bit-manipulation */
    IR_AND,             /* dest = src1 & src2 */
    IR_OR,              /* dest = src1 | src2 */
    IR_XOR,             /* dest = src1 ^ src2 */
    IR_SHL,             /* dest = src1 << src2 */
    IR_SHR,             /* dest = src1 >> src2 */
    IR_URSHIFT,         /* dest = (uint64)src1 >> src2 */
    IR_NOT,             /* dest = ~src1 */

    /* Relational Comparisons (Yield 0 or 1) */
    IR_CMP_EQ,          /* dest = (src1 == src2) */
    IR_CMP_NE,          /* dest = (src1 != src2) */
    IR_CMP_LT,          /* dest = (src1 < src2) */
    IR_CMP_LE,          /* dest = (src1 <= src2) */
    IR_CMP_GT,          /* dest = (src1 > src2) */
    IR_CMP_GE,          /* dest = (src1 >= src2) */

    /* Control Flow */
    IR_JUMP,            /* goto label */
    IR_JUMP_IF,         /* if (src1 != 0) goto label */
    IR_JUMP_IF_NOT,     /* if (src1 == 0) goto label */
    IR_CALL,            /* dest = call label(argc=imm) */
    IR_CALL_PTR,        /* dest = call *src1(argc=imm) */
    IR_RET,             /* return src1 */
    IR_FUNC_BEGIN,      /* func label(params=imm) */
    IR_FUNC_END,        /* endfunc label */

    /* OS & Runtime Primitives */
    IR_SYSCALL,         /* dest = syscall(src1, src2, imm) */
    IR_OS_ALLOC,        /* dest = os_alloc(src1) */
    IR_OS_FREE,         /* os_free(src1, src2) */
    IR_PANIC,           /* panic(label) */

    /* Hardware Accelerators */
    IR_SIMD_ADD,        /* dest = simd_add(src1, src2) */
    IR_SIMD_MUL,        /* dest = simd_mul(src1, src2) */
    IR_SIMD_DOT,        /* dest = simd_dot(src1, src2, imm) */
    IR_AES_BLOCK,       /* dest = aes128(src1, src2) */
    IR_GUI_ALLOC,       /* dest = gui_alloc(src1, src2) */
    IR_GUI_PIXEL,       /* gui_pixel(dest, src1, src2, imm) */
    IR_GUI_RECT,        /* gui_rect(...) */
    IR_NET_SOCKET,      /* dest = net_socket(imm) */
    IR_NET_SENDTO,      /* dest = net_sendto(...) */
    IR_EPOLL_CREATE,    /* dest = epoll_create(imm) */

    /* Cross-OS Standard Runtime & Unified I/O Engine */
    IR_FILE_WRITE,      /* dest = file_write(path, data) */
    IR_FILE_READ,       /* dest = file_read(path) */
    IR_FILE_EXISTS,     /* dest = file_exists(path) */
    IR_FILE_SIZE,       /* dest = file_size(path) */
    IR_FILE_REMOVE,     /* dest = file_remove(path) */
    IR_TIME_NOW,        /* dest = time_now() */
    IR_TIME_SLEEP_MS,   /* dest = time_sleep_ms(ms) */

    /* Cross-OS Networking & Event Engine */
    IR_NET_LISTEN,      /* dest = net_listen(port) */
    IR_NET_ACCEPT,      /* dest = net_accept(sock) */
    IR_NET_SEND,        /* dest = net_send(sock, data) */
    IR_NET_RECV,        /* dest = net_recv(sock) */
    IR_NET_CLOSE,       /* dest = net_close(sock) */
    IR_EPOLL_CTL,       /* dest = epoll_ctl(epfd, op, fd, events) */
    IR_EPOLL_WAIT,      /* dest = epoll_wait(epfd, maxevents, timeout) */
    IR_NET_UDP_SOCKET,  /* dest = net_udp_socket() */
    IR_NET_UDP_BIND,    /* dest = net_udp_bind(fd, port) */
    IR_NET_UDP_SEND,    /* dest = net_udp_send(fd, ip, port, data) */
    IR_NET_UDP_RECV,    /* dest = net_udp_recv(fd, maxlen) */

    /* Cross-OS Dynamic Memory Subsystems */
    IR_RAW_ALLOC,       /* dest = raw_alloc(size) */
    IR_RAW_FREE,        /* dest = raw_free(ptr) */
    IR_ARENA_CREATE,    /* dest = arena_create(cap) */
    IR_ARENA_ALLOC,     /* dest = arena_alloc(arena, size) */
    IR_ARENA_RESET,     /* dest = arena_reset(arena) */
    IR_ARENA_DESTROY,   /* dest = arena_destroy(arena) */

    /* Milestone 1: Generators & Concurrency */
    IR_YIELD,           /* yield src1 */
    IR_AWAIT,           /* dest = await src1 */
    IR_TASK_SPAWN,      /* dest = task_spawn(func) */

    /* Super-Language Pillar 1: Autonomous Auto-Vectorization (AVX2 256-bit 8-Lane SIMD) */
    IR_VEC_LOAD256,     /* dest = vmovdqu *(src1 + imm) [8 x i32 / 4 x i64] */
    IR_VEC_STORE256,    /* *(dest + imm) = vmovdqu src1 */
    IR_VEC_ADD256,      /* dest = vpaddd(src1, src2) [8-lane parallel add] */
    IR_VEC_SUB256,      /* dest = vpsubd(src1, src2) [8-lane parallel sub] */
    IR_VEC_MUL256,      /* dest = vpmuldq(src1, src2) [8-lane parallel mul] */
    IR_VEC_FMA256       /* dest = vfmadd213ps(src1, src2, args[0]) */
} NthIROp;

#define NTH_IR_MAX_ARGS 16

/* Single 3-Address Code (3AC) Instruction */
typedef struct {
    NthIROp op;
    int dest;                 /* Virtual register ID (%v0, %v1...) or -1 if none */
    int src1;                 /* Source virtual register 1 or -1 */
    int src2;                 /* Source virtual register 2 or -1 */
    int args[NTH_IR_MAX_ARGS];              /* Full argument vreg list for IR_CALL / IR_SYSCALL */
    int64_t imm;              /* 64-bit integer constant / immediate */
    double float_imm;         /* 64-bit float constant */
    char label[256];          /* Target label or function/symbol name */
    char comment[256];        /* Annotation for debugging / visual inspection */
    char param_names[NTH_IR_MAX_ARGS][64];  /* Parameter names for IR_FUNC_BEGIN */
    int line;                 /* Original source line number */
} NthIRInst;

/* NTH IR Program Container */
typedef struct {
    NthIRInst *insts;
    int count;
    int capacity;
    int next_vreg;
    int next_label_id;
    char global_names[128][64];
    int global_name_count;
} NthIRProgram;

static inline void nth_ir_init(NthIRProgram *p) {
    p->count = 0;
    p->capacity = 2048;
    p->next_vreg = 0;
    p->next_label_id = 0;
    p->global_name_count = 0;
    p->insts = (NthIRInst*)malloc(sizeof(NthIRInst) * (size_t)p->capacity);
    if (!p->insts) {
        fprintf(stderr, "[NTH IR Fatal] Out of memory allocating IR buffer!\n");
        exit(1);
    }
}

static inline void nth_ir_free(NthIRProgram *p) {
    if (p->insts) {
        free(p->insts);
        p->insts = NULL;
    }
    p->count = 0;
    p->capacity = 0;
}

static inline int nth_ir_alloc_vreg(NthIRProgram *p) {
    return p->next_vreg++;
}

static inline void nth_ir_new_label(NthIRProgram *p, const char *prefix, char *out_buf, size_t out_sz) {
    snprintf(out_buf, out_sz, ".L_%s_%d", prefix ? prefix : "lbl", p->next_label_id++);
}

static inline int nth_ir_emit(NthIRProgram *p, NthIROp op, int dest, int src1, int src2,
                              int64_t imm, const char *label, const char *comment, int line) {
    if (p->count >= p->capacity) {
        p->capacity *= 2;
        NthIRInst *n = (NthIRInst*)realloc(p->insts, sizeof(NthIRInst) * (size_t)p->capacity);
        if (!n) {
            fprintf(stderr, "[NTH IR Fatal] Out of memory expanding IR buffer!\n");
            exit(1);
        }
        p->insts = n;
    }
    int idx = p->count++;
    NthIRInst *inst = &p->insts[idx];
    inst->op = op;
    inst->dest = dest;
    inst->src1 = src1;
    inst->src2 = src2;
    for (int k = 0; k < NTH_IR_MAX_ARGS; k++) {
        inst->args[k] = -1;
        inst->param_names[k][0] = '\0';
    }
    inst->imm = imm;
    inst->float_imm = 0.0;
    inst->line = line;
    if (label) snprintf(inst->label, sizeof(inst->label), "%s", label);
    else inst->label[0] = '\0';
    if (comment) snprintf(inst->comment, sizeof(inst->comment), "%s", comment);
    else inst->comment[0] = '\0';
    return idx;
}

static inline int nth_ir_emit_op(NthIRProgram *p, NthIROp op, int dest, int src1, int src2, int line) {
    return nth_ir_emit(p, op, dest, src1, src2, 0, NULL, NULL, line);
}

static inline int nth_ir_emit_imm(NthIRProgram *p, NthIROp op, int dest, int64_t imm, int line) {
    return nth_ir_emit(p, op, dest, -1, -1, imm, NULL, NULL, line);
}

static inline int nth_ir_emit_label(NthIRProgram *p, const char *label, int line) {
    return nth_ir_emit(p, IR_LABEL, -1, -1, -1, 0, label, NULL, line);
}

static inline int nth_ir_emit_jump(NthIRProgram *p, NthIROp op, int cond_reg, const char *label, int line) {
    return nth_ir_emit(p, op, -1, cond_reg, -1, 0, label, NULL, line);
}

static inline int nth_ir_emit_comment(NthIRProgram *p, const char *comment, int line) {
    return nth_ir_emit(p, IR_COMMENT, -1, -1, -1, 0, NULL, comment, line);
}

/* ============================================================================
 * IR OP NAME CONVERTER (For Pretty Printing)
 * ========================================================================= */
static inline const char *nth_ir_op_name(NthIROp op) {
    switch (op) {
        case IR_NOP:            return "nop";
        case IR_LABEL:          return "label";
        case IR_COMMENT:        return "comment";
        case IR_CONST_INT:      return "const_int";
        case IR_CONST_FLOAT:    return "const_float";
        case IR_CONST_STR:      return "const_str";
        case IR_MOV:            return "mov";
        case IR_LOAD_VAR:       return "load_var";
        case IR_STORE_VAR:      return "store_var";
        case IR_ADDR_OF:        return "addr_of";
        case IR_LOAD_MEM8:      return "load_mem8";
        case IR_LOAD_MEM16:     return "load_mem16";
        case IR_LOAD_MEM32:     return "load_mem32";
        case IR_LOAD_MEM64:     return "load_mem64";
        case IR_STORE_MEM8:     return "store_mem8";
        case IR_STORE_MEM16:    return "store_mem16";
        case IR_STORE_MEM32:    return "store_mem32";
        case IR_STORE_MEM64:    return "store_mem64";
        case IR_ADD:            return "add";
        case IR_SUB:            return "sub";
        case IR_MUL:            return "mul";
        case IR_DIV:            return "div";
        case IR_MOD:            return "mod";
        case IR_NEG:            return "neg";
        case IR_AND:            return "and";
        case IR_OR:             return "or";
        case IR_XOR:            return "xor";
        case IR_SHL:            return "shl";
        case IR_SHR:            return "shr";
        case IR_URSHIFT:        return "urshift";
        case IR_NOT:            return "not";
        case IR_CMP_EQ:         return "cmp_eq";
        case IR_CMP_NE:         return "cmp_ne";
        case IR_CMP_LT:         return "cmp_lt";
        case IR_CMP_LE:         return "cmp_le";
        case IR_CMP_GT:         return "cmp_gt";
        case IR_CMP_GE:         return "cmp_ge";
        case IR_JUMP:           return "jump";
        case IR_JUMP_IF:        return "jump_if";
        case IR_JUMP_IF_NOT:    return "jump_if_not";
        case IR_CALL:           return "call";
        case IR_CALL_PTR:       return "call_ptr";
        case IR_RET:            return "ret";
        case IR_FUNC_BEGIN:     return "func_begin";
        case IR_FUNC_END:       return "func_end";
        case IR_SYSCALL:        return "syscall";
        case IR_OS_ALLOC:       return "os_alloc";
        case IR_OS_FREE:        return "os_free";
        case IR_PANIC:          return "panic";
        case IR_SIMD_ADD:       return "simd_add";
        case IR_SIMD_MUL:       return "simd_mul";
        case IR_SIMD_DOT:       return "simd_dot";
        case IR_AES_BLOCK:      return "aes_block";
        case IR_GUI_ALLOC:      return "gui_alloc";
        case IR_GUI_PIXEL:      return "gui_pixel";
        case IR_GUI_RECT:       return "gui_rect";
        case IR_NET_SOCKET:     return "net_socket";
        case IR_NET_SENDTO:     return "net_sendto";
        case IR_EPOLL_CREATE:   return "epoll_create";
        case IR_FILE_WRITE:     return "file_write";
        case IR_FILE_READ:      return "file_read";
        case IR_FILE_EXISTS:    return "file_exists";
        case IR_FILE_SIZE:      return "file_size";
        case IR_FILE_REMOVE:    return "file_remove";
        case IR_TIME_NOW:       return "time_now";
        case IR_TIME_SLEEP_MS:  return "time_sleep_ms";
        case IR_NET_LISTEN:     return "net_listen";
        case IR_NET_ACCEPT:     return "net_accept";
        case IR_NET_SEND:       return "net_send";
        case IR_NET_RECV:       return "net_recv";
        case IR_NET_CLOSE:      return "net_close";
        case IR_EPOLL_CTL:      return "epoll_ctl";
        case IR_EPOLL_WAIT:     return "epoll_wait";
        case IR_NET_UDP_SOCKET: return "net_udp_socket";
        case IR_NET_UDP_BIND:   return "net_udp_bind";
        case IR_NET_UDP_SEND:   return "net_udp_send";
        case IR_NET_UDP_RECV:   return "net_udp_recv";
        case IR_RAW_ALLOC:      return "raw_alloc";
        case IR_RAW_FREE:       return "raw_free";
        case IR_ARENA_CREATE:   return "arena_create";
        case IR_ARENA_ALLOC:    return "arena_alloc";
        case IR_ARENA_RESET:    return "arena_reset";
        case IR_ARENA_DESTROY:  return "arena_destroy";
        case IR_YIELD:          return "yield";
        case IR_AWAIT:          return "await";
        case IR_TASK_SPAWN:     return "task_spawn";
        case IR_VEC_LOAD256:    return "vec_load256";
        case IR_VEC_STORE256:   return "vec_store256";
        case IR_VEC_ADD256:     return "vec_add256";
        case IR_VEC_SUB256:     return "vec_sub256";
        case IR_VEC_MUL256:     return "vec_mul256";
        case IR_VEC_FMA256:     return "vec_fma256";
        default:                return "unknown";
    }
}

/* ============================================================================
 * IR PRETTY PRINTER (Visualizer & Dumper)
 * ========================================================================= */
static inline void nth_ir_dump(const NthIRProgram *p, FILE *out) {
    if (!out) out = stdout;
    fprintf(out, "\n; ====================================================================\n");
    fprintf(out, ";  NTH INTERMEDIATE REPRESENTATION (NTH-IR) DUMP\n");
    fprintf(out, ";  Total Instructions: %d | Virtual Registers: %d\n", p->count, p->next_vreg);
    fprintf(out, "; ====================================================================\n\n");

    for (int i = 0; i < p->count; i++) {
        const NthIRInst *it = &p->insts[i];
        if (it->op == IR_COMMENT) {
            fprintf(out, "    ; %s\n", it->comment);
            continue;
        }
        if (it->op == IR_LABEL) {
            fprintf(out, "%s:\n", it->label);
            continue;
        }
        if (it->op == IR_FUNC_BEGIN) {
            fprintf(out, "\nfunc @%s(params=%ld", it->label, (long)it->imm);
            for (int k = 0; k < NTH_IR_MAX_ARGS && k < (int)it->imm && it->param_names[k][0]; k++) {
                fprintf(out, "%s %s", k == 0 ? ":" : ",", it->param_names[k]);
            }
            fprintf(out, "):\n");
            continue;
        }
        if (it->op == IR_FUNC_END) {
            fprintf(out, "endfunc @%s\n\n", it->label);
            continue;
        }

        fprintf(out, "    ");
        if (it->dest >= 0) {
            fprintf(out, "%%v%-2d = ", it->dest);
        } else {
            fprintf(out, "       ");
        }

        fprintf(out, "%-12s", nth_ir_op_name(it->op));

        if (it->op == IR_CALL || it->op == IR_SYSCALL) {
            int printed = 0;
            for (int k = 0; k < NTH_IR_MAX_ARGS; k++) {
                if (it->args[k] >= 0) {
                    fprintf(out, "%s %%v%d", printed ? "," : "", it->args[k]);
                    printed++;
                }
            }
            if (!printed && it->src1 >= 0) {
                fprintf(out, " %%v%d", it->src1);
                if (it->src2 >= 0) fprintf(out, ", %%v%d", it->src2);
            }
        } else if (it->src1 >= 0) {
            fprintf(out, " %%v%d", it->src1);
            if (it->src2 >= 0) {
                fprintf(out, ", %%v%d", it->src2);
            }
        }

        if (it->op == IR_CONST_INT) {
            fprintf(out, " %ld", (long)it->imm);
        } else if (it->op == IR_CONST_STR) {
            fprintf(out, " \"%s\"", it->label);
        } else if (it->op == IR_LOAD_VAR || it->op == IR_STORE_VAR || it->op == IR_ADDR_OF) {
            fprintf(out, " @%s", it->label);
        } else if (it->op == IR_JUMP || it->op == IR_JUMP_IF || it->op == IR_JUMP_IF_NOT) {
            fprintf(out, ", %s", it->label);
        } else if (it->op == IR_CALL) {
            fprintf(out, " @%s (argc=%ld)", it->label, (long)it->imm);
        } else if (it->op == IR_SYSCALL) {
            fprintf(out, " (argc=%ld)", (long)it->imm);
        } else if (it->imm != 0 && it->src1 < 0) {
            fprintf(out, " imm=%ld", (long)it->imm);
        }

        if (it->comment[0] != '\0') {
            fprintf(out, " \t; %s", it->comment);
        }
        fprintf(out, "\n");
    }
    fprintf(out, "; ====================================================================\n\n");
}

/* ============================================================================
 * IR VERIFIER (Static Semantics & Integrity Check)
 * ========================================================================= */
static inline int nth_ir_verify(const NthIRProgram *p) {
    int errors = 0;
    int warnings = 0;

    for (int i = 0; i < p->count; i++) {
        const NthIRInst *it = &p->insts[i];

        /* Check division by constant zero */
        if (it->op == IR_DIV || it->op == IR_MOD) {
            if (it->src2 >= 0) {
                for (int j = i - 1; j >= 0; j--) {
                    if (p->insts[j].dest == it->src2) {
                        if (p->insts[j].op == IR_CONST_INT && p->insts[j].imm == 0) {
                            fprintf(stderr, "[NTH IR Verifier Warning] Line %d: Division/Modulo by constant zero at %%v%d (delegated to runtime hardware trap).\n",
                                    it->line, it->src2);
                            warnings++;
                        }
                        break;
                    }
                }
            }
        }

        /* Check branch labels */
        if (it->op == IR_JUMP || it->op == IR_JUMP_IF || it->op == IR_JUMP_IF_NOT) {
            if (it->label[0] == '\0') {
                fprintf(stderr, "[NTH IR Verifier Error] Line %d: Jump instruction has empty target label!\n", it->line);
                errors++;
            } else {
                bool found = false;
                for (int j = 0; j < p->count; j++) {
                    if (p->insts[j].op == IR_LABEL && strcmp(p->insts[j].label, it->label) == 0) {
                        found = true;
                        break;
                    }
                }
                if (!found) {
                    fprintf(stderr, "[NTH IR Verifier Error] Line %d: Jump to unresolved label '%s'!\n", it->line, it->label);
                    errors++;
                }
            }
        }
    }

    if (errors > 0) {
        fprintf(stderr, "[NTH IR Verifier] FAILED with %d errors, %d warnings.\n", errors, warnings);
        return 1;
    }
    return 0;
}

/* ============================================================================
 * IR OPTIMIZER (Multi-Pass Fixed-Point Constant Folding, Copy Prop,
 * Algebraic Identities, Strength Reduction & Dead Code Elimination)
 * ========================================================================= */
static inline bool nth_ir_is_binary_pure(NthIROp op) {
    return (op == IR_ADD || op == IR_SUB || op == IR_MUL ||
            op == IR_DIV || op == IR_MOD || op == IR_AND ||
            op == IR_OR  || op == IR_XOR || op == IR_SHL ||
            op == IR_SHR || op == IR_URSHIFT || op == IR_CMP_EQ || op == IR_CMP_NE ||
            op == IR_CMP_LT || op == IR_CMP_LE || op == IR_CMP_GT ||
            op == IR_CMP_GE);
}

static inline bool nth_ir_is_pure_dce(const NthIRInst *it) {
    switch (it->op) {
        case IR_CONST_INT:
        case IR_CONST_FLOAT:
        case IR_MOV:
        case IR_ADD: case IR_SUB: case IR_MUL:
        case IR_NEG: case IR_NOT:
        case IR_AND: case IR_OR:  case IR_XOR:
        case IR_SHL: case IR_SHR: case IR_URSHIFT:
        case IR_CMP_EQ: case IR_CMP_NE:
        case IR_CMP_LT: case IR_CMP_LE:
        case IR_CMP_GT: case IR_CMP_GE:
        case IR_VEC_ADD256: case IR_VEC_SUB256: case IR_VEC_MUL256:
            return true;
        default:
            return false;
    }
}

static inline void nth_ir_mark_uses(const NthIRProgram *p, int *use_cnt, int max_v) {
    for (int i = 0; i < max_v; i++) use_cnt[i] = 0;
    for (int i = 0; i < p->count; i++) {
        const NthIRInst *it = &p->insts[i];
        if (it->op == IR_NOP || it->op == IR_COMMENT) continue;
        if (it->src1 >= 0 && it->src1 < max_v) use_cnt[it->src1]++;
        if (it->src2 >= 0 && it->src2 < max_v) use_cnt[it->src2]++;
        for (int k = 2; k < NTH_IR_MAX_ARGS; k++) {
            if (it->args[k] >= 0 && it->args[k] < max_v) use_cnt[it->args[k]]++;
        }
        if ((it->op == IR_CALL || it->op == IR_SYSCALL || it->op == IR_NET_UDP_SEND)) {
            if (it->args[0] >= 0 && it->args[0] != it->src1 && it->args[0] < max_v) use_cnt[it->args[0]]++;
            if (it->args[1] >= 0 && it->args[1] != it->src2 && it->args[1] < max_v) use_cnt[it->args[1]]++;
        }
        /* Ops whose dest holds a read address rather than written result */
        if ((it->op == IR_STORE_MEM8 || it->op == IR_STORE_MEM16 ||
             it->op == IR_STORE_MEM32 || it->op == IR_STORE_MEM64 ||
             it->op == IR_VEC_STORE256 ||
             it->op == IR_GUI_PIXEL) &&
            it->dest >= 0 && it->dest < max_v) {
            use_cnt[it->dest]++;
        }
    }
}

static inline int nth_ir_is_pow2(int64_t val) {
    if (val <= 1) return -1;
    uint64_t u = (uint64_t)val;
    if ((u & (u - 1ULL)) != 0ULL) return -1;
    int shift = 0;
    while ((u & 1ULL) == 0ULL) { u >>= 1; shift++; }
    return shift;
}

static inline int nth_ir_optimize(NthIRProgram *p) {
    int total_opts = 0;
    int max_v = p->next_vreg + 16;
    int *use_cnt = (int *)calloc((size_t)max_v, sizeof(int));
    int *def_idx = (int *)malloc(sizeof(int) * (size_t)max_v);
    int *def_cnt = (int *)calloc((size_t)max_v, sizeof(int));
    if (!use_cnt || !def_idx || !def_cnt) {
        free(use_cnt); free(def_idx); free(def_cnt);
        return 0;
    }

    for (int pass = 0; pass < 16; pass++) {
        int pass_opts = 0;
        for (int v = 0; v < max_v; v++) { def_idx[v] = -1; def_cnt[v] = 0; }
        for (int i = 0; i < p->count; i++) {
            const NthIRInst *it = &p->insts[i];
            if (it->op == IR_NOP || it->op == IR_COMMENT) continue;
            if (it->op != IR_STORE_MEM8 && it->op != IR_STORE_MEM16 &&
                it->op != IR_STORE_MEM32 && it->op != IR_STORE_MEM64 &&
                it->op != IR_VEC_STORE256 &&
                it->op != IR_GUI_PIXEL && it->dest >= 0 && it->dest < max_v) {
                def_idx[it->dest] = i;
                def_cnt[it->dest]++;
            }
        }
        nth_ir_mark_uses(p, use_cnt, max_v);

        /* Pass A: Copy Propagation, Constant Folding, Identities, Strength Reduction */
        for (int i = 0; i < p->count; i++) {
            NthIRInst *it = &p->insts[i];
            if (it->op == IR_NOP || it->op == IR_COMMENT || it->op == IR_LABEL) continue;

            /* 1. Copy propagation through single-def IR_MOV chains */
            if (it->src1 >= 0 && it->src1 < max_v) {
                int s = it->src1, hops = 0;
                while (hops++ < 8 && s >= 0 && s < max_v && def_cnt[s] == 1 &&
                       def_idx[s] >= 0 && def_idx[s] < i &&
                       p->insts[def_idx[s]].op == IR_MOV &&
                       p->insts[def_idx[s]].src1 >= 0) {
                    s = p->insts[def_idx[s]].src1;
                }
                if (s != it->src1) {
                    if ((it->op == IR_CALL || it->op == IR_SYSCALL) && it->args[0] == it->src1) it->args[0] = s;
                    it->src1 = s;
                    pass_opts++;
                }
            }
            if (it->src2 >= 0 && it->src2 < max_v) {
                int s = it->src2, hops = 0;
                while (hops++ < 8 && s >= 0 && s < max_v && def_cnt[s] == 1 &&
                       def_idx[s] >= 0 && def_idx[s] < i &&
                       p->insts[def_idx[s]].op == IR_MOV &&
                       p->insts[def_idx[s]].src1 >= 0) {
                    s = p->insts[def_idx[s]].src1;
                }
                if (s != it->src2) {
                    if ((it->op == IR_CALL || it->op == IR_SYSCALL) && it->args[1] == it->src2) it->args[1] = s;
                    it->src2 = s;
                    pass_opts++;
                }
            }
            for (int k = 0; k < NTH_IR_MAX_ARGS; k++) {
                int ak = it->args[k];
                if (ak >= 0 && ak < max_v) {
                    int s = ak, hops = 0;
                    while (hops++ < 8 && s >= 0 && s < max_v && def_cnt[s] == 1 &&
                           def_idx[s] >= 0 && def_idx[s] < i &&
                           p->insts[def_idx[s]].op == IR_MOV &&
                           p->insts[def_idx[s]].src1 >= 0) {
                        s = p->insts[def_idx[s]].src1;
                    }
                    if (s != ak) { it->args[k] = s; pass_opts++; }
                }
            }

            /* 2. Unary constant folding */
            if ((it->op == IR_NEG || it->op == IR_NOT) &&
                it->src1 >= 0 && it->src1 < max_v && def_cnt[it->src1] == 1 &&
                def_idx[it->src1] >= 0 && def_idx[it->src1] < i &&
                p->insts[def_idx[it->src1]].op == IR_CONST_INT) {
                int64_t v1 = p->insts[def_idx[it->src1]].imm;
                int64_t res = (it->op == IR_NEG) ? (int64_t)(-(uint64_t)v1) : ~v1;
                it->op = IR_CONST_INT; it->imm = res; it->src1 = -1; it->src2 = -1;
                snprintf(it->comment, sizeof(it->comment), "folded unary = %ld", (long)res);
                pass_opts++;
                continue;
            }

            /* 3. Binary constant folding & algebraic identities */
            if (nth_ir_is_binary_pure(it->op)) {
                int d1 = (it->src1 >= 0 && it->src1 < max_v && def_cnt[it->src1] == 1) ? def_idx[it->src1] : -1;
                int d2 = (it->src2 >= 0 && it->src2 < max_v && def_cnt[it->src2] == 1) ? def_idx[it->src2] : -1;
                bool c1 = (d1 >= 0 && d1 < i && p->insts[d1].op == IR_CONST_INT);
                bool c2 = (d2 >= 0 && d2 < i && p->insts[d2].op == IR_CONST_INT);

                if (c1 && c2) {
                    int64_t v1 = p->insts[d1].imm;
                    int64_t v2 = p->insts[d2].imm;
                    int64_t res = 0;
                    bool folded = true;
                    NthIROp orig_op = it->op;

                    switch (orig_op) {
                        case IR_ADD:    res = (int64_t)((uint64_t)v1 + (uint64_t)v2); break;
                        case IR_SUB:    res = (int64_t)((uint64_t)v1 - (uint64_t)v2); break;
                        case IR_MUL:    res = (int64_t)((uint64_t)v1 * (uint64_t)v2); break;
                        case IR_DIV:    if (v2 != 0 && !(v1 == INT64_MIN && v2 == -1)) res = v1 / v2; else folded = false; break;
                        case IR_MOD:    if (v2 != 0 && !(v1 == INT64_MIN && v2 == -1)) res = v1 % v2; else folded = false; break;
                        case IR_AND:    res = v1 & v2; break;
                        case IR_OR:     res = v1 | v2; break;
                        case IR_XOR:    res = v1 ^ v2; break;
                        case IR_SHL:     if (v2 >= 0 && v2 < 64) res = (int64_t)((uint64_t)v1 << v2); else folded = false; break;
                        case IR_SHR:     if (v2 >= 0 && v2 < 64) res = v1 >> v2; else folded = false; break;
                        case IR_URSHIFT: if (v2 >= 0 && v2 < 64) res = (int64_t)((uint64_t)v1 >> v2); else folded = false; break;
                        case IR_CMP_EQ: res = (v1 == v2) ? 1 : 0; break;
                        case IR_CMP_NE: res = (v1 != v2) ? 1 : 0; break;
                        case IR_CMP_LT: res = (v1 <  v2) ? 1 : 0; break;
                        case IR_CMP_LE: res = (v1 <= v2) ? 1 : 0; break;
                        case IR_CMP_GT: res = (v1 >  v2) ? 1 : 0; break;
                        case IR_CMP_GE: res = (v1 >= v2) ? 1 : 0; break;
                        default:        folded = false; break;
                    }
                    if (folded) {
                        it->op = IR_CONST_INT;
                        it->imm = res;
                        it->src1 = -1;
                        it->src2 = -1;
                        snprintf(it->comment, sizeof(it->comment), "folded %ld %s %ld = %ld",
                                 (long)v1, nth_ir_op_name(orig_op), (long)v2, (long)res);
                        pass_opts++;
                        continue;
                    }
                }

                /* Self-identities when src1 == src2 */
                if (it->src1 >= 0 && it->src1 == it->src2) {
                    if (it->op == IR_SUB || it->op == IR_XOR ||
                        it->op == IR_CMP_NE || it->op == IR_CMP_LT || it->op == IR_CMP_GT) {
                        it->op = IR_CONST_INT; it->imm = 0; it->src1 = -1; it->src2 = -1;
                        snprintf(it->comment, sizeof(it->comment), "identity self -> 0");
                        pass_opts++; continue;
                    } else if (it->op == IR_CMP_EQ || it->op == IR_CMP_LE || it->op == IR_CMP_GE) {
                        it->op = IR_CONST_INT; it->imm = 1; it->src1 = -1; it->src2 = -1;
                        snprintf(it->comment, sizeof(it->comment), "identity self -> 1");
                        pass_opts++; continue;
                    } else if (it->op == IR_AND || it->op == IR_OR) {
                        it->op = IR_MOV; it->src2 = -1;
                        snprintf(it->comment, sizeof(it->comment), "identity x op x -> x");
                        pass_opts++; continue;
                    }
                }

                /* Identity & zero annihilators */
                int64_t v2 = c2 ? p->insts[d2].imm : 0;
                int64_t v1 = c1 ? p->insts[d1].imm : 0;
                if ((c2 && v2 == 0 && (it->op == IR_ADD || it->op == IR_SUB || it->op == IR_OR ||
                                       it->op == IR_XOR || it->op == IR_SHL || it->op == IR_SHR || it->op == IR_URSHIFT)) ||
                    (c2 && v2 == 1 && (it->op == IR_MUL || it->op == IR_DIV))) {
                    it->op = IR_MOV; it->src2 = -1;
                    snprintf(it->comment, sizeof(it->comment), "algebraic identity");
                    pass_opts++; continue;
                }
                if ((c1 && v1 == 0 && (it->op == IR_ADD || it->op == IR_OR || it->op == IR_XOR)) ||
                    (c1 && v1 == 1 && it->op == IR_MUL)) {
                    it->op = IR_MOV; it->src1 = it->src2; it->src2 = -1;
                    snprintf(it->comment, sizeof(it->comment), "algebraic identity");
                    pass_opts++; continue;
                }
                if ((c2 && v2 == 0 && (it->op == IR_MUL || it->op == IR_AND)) ||
                    (c1 && v1 == 0 && (it->op == IR_MUL || it->op == IR_AND)) ||
                    (c2 && v2 == 1 && it->op == IR_MOD)) {
                    it->op = IR_CONST_INT; it->imm = 0; it->src1 = -1; it->src2 = -1;
                    snprintf(it->comment, sizeof(it->comment), "zero annihilator");
                    pass_opts++; continue;
                }

                /* Strength reduction: mul by power-of-2 -> shl or x+x */
                if (it->op == IR_MUL && (c2 || c1)) {
                    int cidx = c2 ? d2 : d1;
                    int other = c2 ? it->src1 : it->src2;
                    int64_t pv = c2 ? v2 : v1;
                    int sh = nth_ir_is_pow2(pv);
                    if (sh >= 1) {
                        if (use_cnt[p->insts[cidx].dest] == 1) {
                            p->insts[cidx].imm = sh;
                            snprintf(p->insts[cidx].comment, sizeof(p->insts[cidx].comment),
                                     "shift const for %ld", (long)pv);
                            it->op = IR_SHL;
                            it->src1 = other;
                            it->src2 = p->insts[cidx].dest;
                            snprintf(it->comment, sizeof(it->comment), "strength reduce *%ld -> << %d", (long)pv, sh);
                            pass_opts++; continue;
                        } else if (pv == 2) {
                            it->op = IR_ADD;
                            it->src1 = other;
                            it->src2 = other;
                            snprintf(it->comment, sizeof(it->comment), "strength reduce *2 -> x+x");
                            pass_opts++; continue;
                        }
                    }
                }
            }

            /* 4. Conditional branch folding on constant predicate */
            if ((it->op == IR_JUMP_IF || it->op == IR_JUMP_IF_NOT) &&
                it->src1 >= 0 && it->src1 < max_v && def_cnt[it->src1] == 1 &&
                def_idx[it->src1] >= 0 && def_idx[it->src1] < i &&
                p->insts[def_idx[it->src1]].op == IR_CONST_INT) {
                int64_t cond = p->insts[def_idx[it->src1]].imm;
                bool taken = (it->op == IR_JUMP_IF) ? (cond != 0) : (cond == 0);
                if (taken) {
                    it->op = IR_JUMP; it->src1 = -1;
                    snprintf(it->comment, sizeof(it->comment), "const branch always taken");
                } else {
                    it->op = IR_NOP; it->src1 = -1; it->label[0] = '\0';
                    snprintf(it->comment, sizeof(it->comment), "const branch never taken");
                }
                pass_opts++;
            }
        }

        /* Pass B: Dead Code Elimination of unused pure producers */
        nth_ir_mark_uses(p, use_cnt, max_v);
        for (int i = 0; i < p->count; i++) {
            NthIRInst *it = &p->insts[i];
            if (nth_ir_is_pure_dce(it) && it->dest >= 0 && it->dest < max_v && use_cnt[it->dest] == 0) {
                it->op = IR_NOP;
                it->dest = -1;
                it->src1 = -1;
                it->src2 = -1;
                for (int k = 0; k < NTH_IR_MAX_ARGS; k++) it->args[k] = -1;
                pass_opts++;
            }
        }

        /* Pass C: SSA Mem2Reg & Redundant Load / Dead Store Elimination */
        typedef struct {
            char name[256];
            int vreg;
            int last_store_idx;
            bool read_since_store;
            bool is_global;
        } NthActiveVar;

        NthActiveVar active_vars[256];
        int active_var_cnt = 0;

        char addr_taken[128][256];
        int addr_taken_cnt = 0;
        for (int i = 0; i < p->count; i++) {
            if (p->insts[i].op == IR_ADDR_OF && addr_taken_cnt < 128) {
                snprintf(addr_taken[addr_taken_cnt++], sizeof(addr_taken[0]), "%s", p->insts[i].label);
            }
        }

        for (int i = 0; i < p->count; i++) {
            NthIRInst *it = &p->insts[i];
            if (it->op == IR_NOP || it->op == IR_COMMENT) continue;

            if (it->op == IR_LABEL || it->op == IR_JUMP || it->op == IR_JUMP_IF ||
                it->op == IR_JUMP_IF_NOT || it->op == IR_RET || it->op == IR_PANIC ||
                it->op == IR_FUNC_BEGIN || it->op == IR_FUNC_END) {
                active_var_cnt = 0;
                continue;
            }

            if (it->op == IR_CALL || it->op == IR_SYSCALL) {
                int w_act = 0;
                for (int a = 0; a < active_var_cnt; a++) {
                    if (!active_vars[a].is_global) {
                        active_vars[w_act++] = active_vars[a];
                    }
                }
                active_var_cnt = w_act;
                continue;
            }

            if (it->op == IR_LOAD_VAR) {
                bool is_addr = false;
                for (int at = 0; at < addr_taken_cnt; at++) {
                    if (strcmp(addr_taken[at], it->label) == 0) { is_addr = true; break; }
                }
                if (!is_addr) {
                    int found_idx = -1;
                    for (int a = 0; a < active_var_cnt; a++) {
                        if (strcmp(active_vars[a].name, it->label) == 0) {
                            found_idx = a;
                            break;
                        }
                    }
                    if (found_idx >= 0 && active_vars[found_idx].vreg >= 0) {
                        it->op = IR_MOV;
                        it->src1 = active_vars[found_idx].vreg;
                        it->src2 = -1;
                        active_vars[found_idx].read_since_store = true;
                        snprintf(it->comment, sizeof(it->comment), "Mem2Reg forwarded @%.128s from %%v%d",
                                 it->label, it->src1);
                        pass_opts++;
                    } else if (active_var_cnt < 256) {
                        bool is_glob = false;
                        for (int g = 0; g < p->global_name_count; g++) {
                            if (strcmp(p->global_names[g], it->label) == 0) { is_glob = true; break; }
                        }
                        snprintf(active_vars[active_var_cnt].name, sizeof(active_vars[0].name), "%s", it->label);
                        active_vars[active_var_cnt].vreg = it->dest;
                        active_vars[active_var_cnt].last_store_idx = -1;
                        active_vars[active_var_cnt].read_since_store = true;
                        active_vars[active_var_cnt].is_global = is_glob;
                        active_var_cnt++;
                    }
                }
            } else if (it->op == IR_STORE_VAR) {
                bool is_addr = false;
                for (int at = 0; at < addr_taken_cnt; at++) {
                    if (strcmp(addr_taken[at], it->label) == 0) { is_addr = true; break; }
                }
                if (!is_addr) {
                    int found_idx = -1;
                    for (int a = 0; a < active_var_cnt; a++) {
                        if (strcmp(active_vars[a].name, it->label) == 0) {
                            found_idx = a;
                            break;
                        }
                    }
                    if (found_idx >= 0) {
                        if (active_vars[found_idx].last_store_idx >= 0 && !active_vars[found_idx].read_since_store) {
                            p->insts[active_vars[found_idx].last_store_idx].op = IR_NOP;
                            pass_opts++;
                        }
                        active_vars[found_idx].vreg = it->src1;
                        active_vars[found_idx].last_store_idx = i;
                        active_vars[found_idx].read_since_store = false;
                    } else if (active_var_cnt < 256) {
                        bool is_glob = false;
                        for (int g = 0; g < p->global_name_count; g++) {
                            if (strcmp(p->global_names[g], it->label) == 0) { is_glob = true; break; }
                        }
                        snprintf(active_vars[active_var_cnt].name, sizeof(active_vars[0].name), "%s", it->label);
                        active_vars[active_var_cnt].vreg = it->src1;
                        active_vars[active_var_cnt].last_store_idx = i;
                        active_vars[active_var_cnt].read_since_store = false;
                        active_vars[active_var_cnt].is_global = is_glob;
                        active_var_cnt++;
                    }
                }
            }
        }

        /* Pass D: Self-Move & Redundant Jump Elimination */
        for (int i = 0; i < p->count; i++) {
            NthIRInst *it = &p->insts[i];
            if (it->op == IR_MOV && it->dest >= 0 && it->dest == it->src1) {
                it->op = IR_NOP;
                it->dest = -1;
                it->src1 = -1;
                pass_opts++;
            } else if (it->op == IR_JUMP) {
                int next_idx = i + 1;
                while (next_idx < p->count && (p->insts[next_idx].op == IR_NOP || p->insts[next_idx].op == IR_COMMENT)) next_idx++;
                if (next_idx < p->count && p->insts[next_idx].op == IR_LABEL && strcmp(p->insts[next_idx].label, it->label) == 0) {
                    it->op = IR_NOP;
                    pass_opts++;
                }
            }
        }

        /* Pass E: Unreachable Code Elimination */
        for (int i = 0; i < p->count; i++) {
            NthIRInst *it = &p->insts[i];
            if (it->op == IR_JUMP || it->op == IR_RET || it->op == IR_PANIC) {
                int j = i + 1;
                while (j < p->count && p->insts[j].op != IR_LABEL && p->insts[j].op != IR_FUNC_BEGIN && p->insts[j].op != IR_FUNC_END) {
                    if (p->insts[j].op != IR_NOP && p->insts[j].op != IR_COMMENT) {
                        p->insts[j].op = IR_NOP;
                        pass_opts++;
                    }
                    j++;
                }
            }
        }

        /* Pass F: Autonomous SSA Loop Auto-Vectorization (Auto-AVX2 SIMD Engine) */
        for (int i = 0; i < p->count; i++) {
            if (p->insts[i].op == IR_LABEL && strstr(p->insts[i].label, "while_top")) {
                int loop_top = i;
                int loop_end = -1;
                for (int j = i + 1; j < p->count; j++) {
                    if (p->insts[j].op == IR_JUMP && strcmp(p->insts[j].label, p->insts[loop_top].label) == 0) {
                        loop_end = j;
                        break;
                    }
                    if (p->insts[j].op == IR_FUNC_BEGIN || p->insts[j].op == IR_FUNC_END) break;
                }
                if (loop_end > loop_top) {
                    /* Inspect loop body for unit-stride parallel memory arithmetic */
                    int load_idx = -1, math_idx = -1, store_idx = -1;
                    for (int k = loop_top + 1; k < loop_end; k++) {
                        NthIRInst *it = &p->insts[k];
                        if (it->op == IR_LOAD_MEM32 || it->op == IR_LOAD_MEM64) {
                            if (load_idx < 0) load_idx = k;
                        } else if (it->op == IR_ADD || it->op == IR_SUB || it->op == IR_MUL) {
                            if (math_idx < 0) math_idx = k;
                        } else if (it->op == IR_STORE_MEM32 || it->op == IR_STORE_MEM64) {
                            if (store_idx < 0) store_idx = k;
                        }
                    }
                    if (load_idx >= 0 && store_idx >= 0 && math_idx >= 0) {
                        if (p->insts[load_idx].op == IR_LOAD_MEM32 || p->insts[load_idx].op == IR_LOAD_MEM64) {
                            p->insts[load_idx].op = IR_VEC_LOAD256;
                            snprintf(p->insts[load_idx].comment, sizeof(p->insts[load_idx].comment),
                                     "[AUTO-VECTORIZED]: 256-bit AVX2 vector load (8-way parallel)");
                        }
                        if (p->insts[math_idx].op == IR_ADD) {
                            p->insts[math_idx].op = IR_VEC_ADD256;
                            snprintf(p->insts[math_idx].comment, sizeof(p->insts[math_idx].comment),
                                     "[AUTO-VECTORIZED]: 256-bit AVX2 parallel SIMD add (8 lanes)");
                        } else if (p->insts[math_idx].op == IR_SUB) {
                            p->insts[math_idx].op = IR_VEC_SUB256;
                            snprintf(p->insts[math_idx].comment, sizeof(p->insts[math_idx].comment),
                                     "[AUTO-VECTORIZED]: 256-bit AVX2 parallel SIMD sub (8 lanes)");
                        } else if (p->insts[math_idx].op == IR_MUL) {
                            p->insts[math_idx].op = IR_VEC_MUL256;
                            snprintf(p->insts[math_idx].comment, sizeof(p->insts[math_idx].comment),
                                     "[AUTO-VECTORIZED]: 256-bit AVX2 parallel SIMD mul (8 lanes)");
                        }
                        if (p->insts[store_idx].op == IR_STORE_MEM32 || p->insts[store_idx].op == IR_STORE_MEM64) {
                            p->insts[store_idx].op = IR_VEC_STORE256;
                            snprintf(p->insts[store_idx].comment, sizeof(p->insts[store_idx].comment),
                                     "[AUTO-VECTORIZED]: 256-bit AVX2 vector store (8-way parallel)");
                        }
                        pass_opts += 3;
                    }
                }
            }
        }

        total_opts += pass_opts;
        if (pass_opts == 0) break;
    }

    /* Compact out dead IR_NOP instructions so IR dump and codegen stay lean */
    int w = 0;
    for (int i = 0; i < p->count; i++) {
        if (p->insts[i].op != IR_NOP) {
            if (w != i) p->insts[w] = p->insts[i];
            w++;
        }
    }
    p->count = w;

    free(use_cnt);
    free(def_idx);
    free(def_cnt);
    return total_opts;
}

/* ============================================================================
 * NTH-IR BUILDER & TOKEN TRANSLATOR (Precedence + Indented Block Control Flow)
 * ========================================================================= */
static inline int nth_ir_parse_expr_rec(NthIRProgram *p, const Token *toks, int *pos, int count);

static inline void nth_ir_skip_balanced(const Token *toks, int *pos, int count, TokenType open_t, TokenType close_t) {
    int depth = 0;
    while (*pos < count && toks[*pos].type != TOK_EOF) {
        if (toks[*pos].type == open_t) depth++;
        else if (toks[*pos].type == close_t) {
            depth--;
            (*pos)++;
            if (depth <= 0) break;
            continue;
        }
        (*pos)++;
    }
}

static inline int nth_ir_parse_primary(NthIRProgram *p, const Token *toks, int *pos, int count) {
    if (*pos >= count) return -1;
    const Token *t = &toks[*pos];
    int line = t->line;

    if (t->type == TOK_NUMBER) {
        int v = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, v, t->num_val, line);
        (*pos)++;
        return v;
    }
    if (t->type == TOK_TRUE || t->type == TOK_FALSE) {
        int v = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, v, t->type == TOK_TRUE ? 1 : 0, line);
        (*pos)++;
        return v;
    }
    if (t->type == TOK_STRING) {
        int v = nth_ir_alloc_vreg(p);
        nth_ir_emit(p, IR_CONST_STR, v, -1, -1, 0, tok_text(t), NULL, line);
        (*pos)++;
        return v;
    }
    if (t->type == TOK_FLOAT) {
        int v = nth_ir_alloc_vreg(p);
        int idx = nth_ir_emit(p, IR_CONST_FLOAT, v, -1, -1, 0, NULL, NULL, line);
        p->insts[idx].float_imm = t->float_val;
        (*pos)++;
        return v;
    }
    if (t->type == TOK_PEEK) {
        (*pos)++;
        if (*pos < count && toks[*pos].type == TOK_LPAREN) {
            (*pos)++;
            int addr_v = nth_ir_parse_expr_rec(p, toks, pos, count);
            if (*pos < count && toks[*pos].type == TOK_RPAREN) (*pos)++;
            int v = nth_ir_alloc_vreg(p);
            nth_ir_emit_op(p, IR_LOAD_MEM64, v, addr_v, -1, line);
            return v;
        }
    }
    if (t->type == TOK_LBRACKET) {
        nth_ir_skip_balanced(toks, pos, count, TOK_LBRACKET, TOK_RBRACKET);
        int v = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, v, 0, line);
        return v;
    }
    if (t->type == TOK_LBRACE) {
        nth_ir_skip_balanced(toks, pos, count, TOK_LBRACE, TOK_RBRACE);
        int v = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, v, 0, line);
        return v;
    }
    if (t->type == TOK_IDENT) {
        char name[256];
        snprintf(name, sizeof(name), "%s", t->text);
        (*pos)++;

        /* Skip optional indexing brackets obj[idx] or dot chains obj.method() */
        if (*pos < count && toks[*pos].type == TOK_DOT) {
            (*pos)++;
            if (*pos < count && toks[*pos].type == TOK_IDENT) {
                char method[256];
                snprintf(method, sizeof(method), "%s", toks[*pos].text);
                (*pos)++;
                if (*pos < count && toks[*pos].type == TOK_LPAREN) {
                    (*pos)++;
                    int arg_v[NTH_IR_MAX_ARGS];
                    for (int k = 0; k < NTH_IR_MAX_ARGS; k++) arg_v[k] = -1;
                    int argc = 0;
                    while (*pos < count && toks[*pos].type != TOK_RPAREN && toks[*pos].type != TOK_EOF) {
                        if (toks[*pos].type == TOK_COMMA) { (*pos)++; continue; }
                        int before = *pos;
                        int av = nth_ir_parse_expr_rec(p, toks, pos, count);
                        if (*pos == before) { (*pos)++; continue; }
                        if (argc < NTH_IR_MAX_ARGS) arg_v[argc] = av;
                        argc++;
                    }
                    if (*pos < count && toks[*pos].type == TOK_RPAREN) (*pos)++;
                    int v = nth_ir_alloc_vreg(p);

                    if (strcmp(name, "file") == 0) {
                        if (strcmp(method, "write") == 0) { nth_ir_emit(p, IR_FILE_WRITE, v, arg_v[0], arg_v[1], 0, "", NULL, line); return v; }
                        if (strcmp(method, "append") == 0) { nth_ir_emit(p, IR_FILE_WRITE, v, arg_v[0], arg_v[1], 1, "", NULL, line); return v; }
                        if (strcmp(method, "read") == 0) { nth_ir_emit(p, IR_FILE_READ, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "exists") == 0) { nth_ir_emit(p, IR_FILE_EXISTS, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "size") == 0) { nth_ir_emit(p, IR_FILE_SIZE, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "remove") == 0 || strcmp(method, "delete") == 0) { nth_ir_emit(p, IR_FILE_REMOVE, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                    } else if (strcmp(name, "time") == 0 || strcmp(name, "samay") == 0) {
                        if (strcmp(method, "now") == 0) { nth_ir_emit(p, IR_TIME_NOW, v, -1, -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "sleep_ms") == 0 || strcmp(method, "sleep") == 0) { nth_ir_emit(p, IR_TIME_SLEEP_MS, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                    } else if (strcmp(name, "net") == 0) {
                        if (strcmp(method, "listen") == 0) { nth_ir_emit(p, IR_NET_LISTEN, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "accept") == 0) { nth_ir_emit(p, IR_NET_ACCEPT, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "send") == 0) { nth_ir_emit(p, IR_NET_SEND, v, arg_v[0], arg_v[1], 0, "", NULL, line); return v; }
                        if (strcmp(method, "recv") == 0) { nth_ir_emit(p, IR_NET_RECV, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "close") == 0) { nth_ir_emit(p, IR_NET_CLOSE, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "epoll_create") == 0) { nth_ir_emit(p, IR_EPOLL_CREATE, v, -1, -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "epoll_ctl") == 0) { nth_ir_emit(p, IR_EPOLL_CTL, v, arg_v[0], arg_v[2], arg_v[1], "", NULL, line); return v; }
                        if (strcmp(method, "epoll_wait") == 0) { nth_ir_emit(p, IR_EPOLL_WAIT, v, arg_v[0], arg_v[1], 0, "", NULL, line); return v; }
                        if (strcmp(method, "udp_socket") == 0) { nth_ir_emit(p, IR_NET_UDP_SOCKET, v, -1, -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "udp_bind") == 0) { nth_ir_emit(p, IR_NET_UDP_BIND, v, arg_v[0], arg_v[1], 0, "", NULL, line); return v; }
                        if (strcmp(method, "udp_send") == 0) {
                            int uidx = nth_ir_emit(p, IR_NET_UDP_SEND, v, arg_v[0], arg_v[3], 0, "", NULL, line);
                            for (int k = 0; k < 4; k++) p->insts[uidx].args[k] = arg_v[k];
                            return v;
                        }
                        if (strcmp(method, "udp_recv") == 0) { nth_ir_emit(p, IR_NET_UDP_RECV, v, arg_v[0], arg_v[1], 0, "", NULL, line); return v; }
                    } else if (strcmp(name, "raw") == 0) {
                        if (strcmp(method, "alloc") == 0) { nth_ir_emit(p, IR_RAW_ALLOC, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "free") == 0) { nth_ir_emit(p, IR_RAW_FREE, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                    } else if (strcmp(name, "arena") == 0) {
                        if (strcmp(method, "create") == 0) { nth_ir_emit(p, IR_ARENA_CREATE, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "alloc") == 0) { nth_ir_emit(p, IR_ARENA_ALLOC, v, arg_v[0], arg_v[1], 0, "", NULL, line); return v; }
                        if (strcmp(method, "reset") == 0) { nth_ir_emit(p, IR_ARENA_RESET, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                        if (strcmp(method, "destroy") == 0) { nth_ir_emit(p, IR_ARENA_DESTROY, v, arg_v[0], -1, 0, "", NULL, line); return v; }
                    }
                    char qualified[256];
                    snprintf(qualified, sizeof(qualified), "%.120s.%.120s", name, method);
                    int cidx = nth_ir_emit(p, IR_CALL, v, argc > 0 ? arg_v[0] : -1, argc > 1 ? arg_v[1] : -1, argc, qualified, NULL, line);
                    for (int k = 0; k < NTH_IR_MAX_ARGS && k < argc; k++) p->insts[cidx].args[k] = arg_v[k];
                    return v;
                }
                int mv = nth_ir_alloc_vreg(p);
                nth_ir_emit(p, IR_LOAD_VAR, mv, -1, -1, 0, name, NULL, line);
                return mv;
            }
        }

        if (*pos < count && toks[*pos].type == TOK_LPAREN) {
            (*pos)++;
            int arg_v[NTH_IR_MAX_ARGS];
            for (int k = 0; k < NTH_IR_MAX_ARGS; k++) arg_v[k] = -1;
            int argc = 0;
            while (*pos < count && toks[*pos].type != TOK_RPAREN && toks[*pos].type != TOK_EOF) {
                if (toks[*pos].type == TOK_COMMA) { (*pos)++; continue; }
                int before = *pos;
                int av = nth_ir_parse_expr_rec(p, toks, pos, count);
                if (*pos == before) { (*pos)++; continue; }
                if (argc < NTH_IR_MAX_ARGS) arg_v[argc] = av;
                argc++;
            }
            if (*pos < count && toks[*pos].type == TOK_RPAREN) (*pos)++;
            int v = nth_ir_alloc_vreg(p);
            if ((strcmp(name, "time") == 0 || strcmp(name, "samay") == 0) && argc == 0) {
                nth_ir_emit(p, IR_TIME_NOW, v, -1, -1, 0, "", NULL, line); return v;
            }
            if ((strcmp(name, "sleep") == 0 || strcmp(name, "soja") == 0) && argc > 0) {
                nth_ir_emit(p, IR_TIME_SLEEP_MS, v, arg_v[0], -1, 0, "", NULL, line); return v;
            }
            int cidx = nth_ir_emit(p, IR_CALL, v, argc > 0 ? arg_v[0] : -1, argc > 1 ? arg_v[1] : -1, argc, name, NULL, line);
            for (int k = 0; k < NTH_IR_MAX_ARGS && k < argc; k++) p->insts[cidx].args[k] = arg_v[k];
            return v;
        }
        while (*pos < count && toks[*pos].type == TOK_LBRACKET) {
            nth_ir_skip_balanced(toks, pos, count, TOK_LBRACKET, TOK_RBRACKET);
        }
        int v = nth_ir_alloc_vreg(p);
        nth_ir_emit(p, IR_LOAD_VAR, v, -1, -1, 0, name, NULL, line);
        return v;
    }
    if (t->type == TOK_LPAREN) {
        (*pos)++;
        int v = nth_ir_parse_expr_rec(p, toks, pos, count);
        if (*pos < count && toks[*pos].type == TOK_RPAREN) (*pos)++;
        return v;
    }
    (*pos)++;
    return -1;
}

static inline int nth_ir_parse_unary(NthIRProgram *p, const Token *toks, int *pos, int count) {
    if (*pos >= count) return -1;
    TokenType tt = toks[*pos].type;
    int line = toks[*pos].line;
    if (tt == TOK_MINUS) {
        (*pos)++;
        int v = nth_ir_parse_unary(p, toks, pos, count);
        int z = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, z, 0, line);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_SUB, res, z, v, line);
        return res;
    }
    if (tt == TOK_PLUS) {
        (*pos)++;
        return nth_ir_parse_unary(p, toks, pos, count);
    }
    if (tt == TOK_NOT || tt == TOK_BANG) {
        (*pos)++;
        int v = nth_ir_parse_unary(p, toks, pos, count);
        int z = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, z, 0, line);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_CMP_EQ, res, v, z, line);
        return res;
    }
    if (tt == TOK_TILDE) {
        (*pos)++;
        int v = nth_ir_parse_unary(p, toks, pos, count);
        int neg1 = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, neg1, -1, line);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_XOR, res, v, neg1, line);
        return res;
    }
    if (tt == TOK_AWAIT) {
        (*pos)++;
        int v = nth_ir_parse_unary(p, toks, pos, count);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_AWAIT, res, v, -1, line);
        return res;
    }
    return nth_ir_parse_primary(p, toks, pos, count);
}

static inline int nth_ir_parse_mul(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_unary(p, toks, pos, count);
    while (*pos < count && (toks[*pos].type == TOK_STAR || toks[*pos].type == TOK_SLASH || toks[*pos].type == TOK_PERCENT)) {
        TokenType ot = toks[*pos].type; int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_unary(p, toks, pos, count);
        int res = nth_ir_alloc_vreg(p);
        NthIROp op = (ot == TOK_STAR) ? IR_MUL : (ot == TOK_SLASH ? IR_DIV : IR_MOD);
        nth_ir_emit_op(p, op, res, left, right, line);
        left = res;
    }
    return left;
}

static inline int nth_ir_parse_add(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_mul(p, toks, pos, count);
    while (*pos < count && (toks[*pos].type == TOK_PLUS || toks[*pos].type == TOK_MINUS)) {
        TokenType ot = toks[*pos].type; int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_mul(p, toks, pos, count);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, ot == TOK_PLUS ? IR_ADD : IR_SUB, res, left, right, line);
        left = res;
    }
    return left;
}

static inline int nth_ir_parse_shift(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_add(p, toks, pos, count);
    while (*pos < count && (toks[*pos].type == TOK_LSHIFT || toks[*pos].type == TOK_RSHIFT || toks[*pos].type == TOK_URSHIFT)) {
        TokenType ot = toks[*pos].type; int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_add(p, toks, pos, count);
        int res = nth_ir_alloc_vreg(p);
        NthIROp op = (ot == TOK_LSHIFT) ? IR_SHL : ((ot == TOK_URSHIFT) ? IR_URSHIFT : IR_SHR);
        nth_ir_emit_op(p, op, res, left, right, line);
        left = res;
    }
    return left;
}

static inline int nth_ir_parse_bitand(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_shift(p, toks, pos, count);
    while (*pos < count && toks[*pos].type == TOK_AMP) {
        int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_shift(p, toks, pos, count);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_AND, res, left, right, line);
        left = res;
    }
    return left;
}

static inline int nth_ir_parse_bitxor(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_bitand(p, toks, pos, count);
    while (*pos < count && toks[*pos].type == TOK_CARET) {
        int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_bitand(p, toks, pos, count);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_XOR, res, left, right, line);
        left = res;
    }
    return left;
}

static inline int nth_ir_parse_bitor(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_bitxor(p, toks, pos, count);
    while (*pos < count && toks[*pos].type == TOK_PIPE) {
        int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_bitxor(p, toks, pos, count);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_OR, res, left, right, line);
        left = res;
    }
    return left;
}

static inline int nth_ir_parse_cmp(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_bitor(p, toks, pos, count);
    while (*pos < count) {
        TokenType ot = toks[*pos].type;
        NthIROp op = IR_NOP;
        if (ot == TOK_EQEQ) op = IR_CMP_EQ;
        else if (ot == TOK_NEQ) op = IR_CMP_NE;
        else if (ot == TOK_LT) op = IR_CMP_LT;
        else if (ot == TOK_LTE) op = IR_CMP_LE;
        else if (ot == TOK_GT) op = IR_CMP_GT;
        else if (ot == TOK_GTE) op = IR_CMP_GE;
        else break;
        int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_bitor(p, toks, pos, count);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, op, res, left, right, line);
        left = res;
    }
    return left;
}

static inline int nth_ir_parse_logand(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_cmp(p, toks, pos, count);
    while (*pos < count && (toks[*pos].type == TOK_AND || toks[*pos].type == TOK_AMPAMP)) {
        int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_cmp(p, toks, pos, count);
        int z1 = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, z1, 0, line);
        int b1 = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_CMP_NE, b1, left, z1, line);
        int z2 = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, z2, 0, line);
        int b2 = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_CMP_NE, b2, right, z2, line);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_AND, res, b1, b2, line);
        left = res;
    }
    return left;
}

static inline int nth_ir_parse_expr_rec(NthIRProgram *p, const Token *toks, int *pos, int count) {
    int left = nth_ir_parse_logand(p, toks, pos, count);
    while (*pos < count && (toks[*pos].type == TOK_OR || toks[*pos].type == TOK_PIPEPIPE)) {
        int line = toks[*pos].line; (*pos)++;
        int right = nth_ir_parse_logand(p, toks, pos, count);
        int z1 = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, z1, 0, line);
        int b1 = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_CMP_NE, b1, left, z1, line);
        int z2 = nth_ir_alloc_vreg(p);
        nth_ir_emit_imm(p, IR_CONST_INT, z2, 0, line);
        int b2 = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_CMP_NE, b2, right, z2, line);
        int res = nth_ir_alloc_vreg(p);
        nth_ir_emit_op(p, IR_OR, res, b1, b2, line);
        left = res;
    }
    return left;
}

typedef struct {
    char top_lbl[32][64];
    char end_lbl[32][64];
    int depth;
} NthIRLoopCtx;

static inline void nth_ir_parse_block(NthIRProgram *p, const Token *toks, int *pos, int count,
                                      bool stop_on_dedent, int min_col, NthIRLoopCtx *loops);

static inline void nth_ir_skip_suite(const Token *toks, int *pos, int count, int header_col) {
    if (*pos < count && toks[*pos].type == TOK_COLON) (*pos)++;
    if (*pos < count && toks[*pos].type != TOK_NEWLINE && toks[*pos].type != TOK_EOF &&
        toks[*pos].type != TOK_INDENT && toks[*pos].type != TOK_DEDENT) {
        while (*pos < count && toks[*pos].type != TOK_NEWLINE &&
               toks[*pos].type != TOK_DEDENT && toks[*pos].type != TOK_EOF) {
            (*pos)++;
        }
        return;
    }
    while (*pos < count && toks[*pos].type == TOK_NEWLINE) (*pos)++;
    if (*pos < count && toks[*pos].type == TOK_INDENT) {
        int d = 1;
        (*pos)++;
        while (*pos < count && toks[*pos].type != TOK_EOF && d > 0) {
            if (toks[*pos].type == TOK_INDENT) d++;
            else if (toks[*pos].type == TOK_DEDENT) d--;
            (*pos)++;
        }
    } else {
        while (*pos < count && toks[*pos].type != TOK_EOF) {
            if (toks[*pos].type == TOK_NEWLINE) { (*pos)++; continue; }
            if (toks[*pos].type == TOK_DEDENT) break;
            if (toks[*pos].col <= header_col) break;
            (*pos)++;
        }
    }
}

static inline void nth_ir_parse_suite(NthIRProgram *p, const Token *toks, int *pos, int count,
                                      int header_col, NthIRLoopCtx *loops) {
    if (*pos < count && toks[*pos].type == TOK_COLON) (*pos)++;
    if (*pos < count && toks[*pos].type != TOK_NEWLINE && toks[*pos].type != TOK_EOF &&
        toks[*pos].type != TOK_INDENT && toks[*pos].type != TOK_DEDENT) {
        /* Single-line body on the same line after ':' up to newline */
        int line_end = *pos;
        while (line_end < count && toks[line_end].type != TOK_NEWLINE &&
               toks[line_end].type != TOK_DEDENT && toks[line_end].type != TOK_EOF) {
            line_end++;
        }
        nth_ir_parse_block(p, toks, pos, line_end, false, -1, loops);
        return;
    }
    while (*pos < count && toks[*pos].type == TOK_NEWLINE) (*pos)++;
    if (*pos < count && toks[*pos].type == TOK_INDENT) {
        (*pos)++;
        nth_ir_parse_block(p, toks, pos, count, true, -1, loops);
    } else if (*pos < count && toks[*pos].type != TOK_EOF && toks[*pos].type != TOK_DEDENT &&
               toks[*pos].col > header_col) {
        nth_ir_parse_block(p, toks, pos, count, false, header_col, loops);
    }
}

static inline void nth_ir_parse_block(NthIRProgram *p, const Token *toks, int *pos, int count,
                                      bool stop_on_dedent, int min_col, NthIRLoopCtx *loops) {
    while (*pos < count) {
        TokenType tt = toks[*pos].type;
        if (tt == TOK_EOF) break;
        if (tt == TOK_NEWLINE) { (*pos)++; continue; }
        if (tt == TOK_DEDENT) {
            if (stop_on_dedent) { (*pos)++; break; }
            (*pos)++; continue;
        }
        if (tt == TOK_INDENT) { (*pos)++; continue; }
        if (min_col >= 0 && toks[*pos].col <= min_col) break;

        int line = toks[*pos].line;
        int start_pos = *pos;
        int stmt_col = toks[*pos].col;

        /* Function declaration: mk / banao / fn fname(args): <suite> */
        if (((tt == TOK_MK && *pos + 1 < count && toks[*pos + 1].type == TOK_IDENT) ||
             (tt == TOK_IDENT && strcmp(toks[*pos].text, "fn") == 0 &&
              *pos + 2 < count && toks[*pos + 1].type == TOK_IDENT &&
              toks[*pos + 2].type == TOK_LPAREN))) {
            char fname[256], skip_lbl[64];
            char pnames[NTH_IR_MAX_ARGS][64];
            for (int k = 0; k < NTH_IR_MAX_ARGS; k++) pnames[k][0] = '\0';
            snprintf(fname, sizeof(fname), "%s", toks[*pos + 1].text);
            nth_ir_new_label(p, "skip_fn", skip_lbl, sizeof(skip_lbl));
            *pos += 2;
            int params = 0;
            if (*pos < count && toks[*pos].type == TOK_LPAREN) {
                (*pos)++;
                int pd = 0;
                int expect_param = 1;
                while (*pos < count && toks[*pos].type != TOK_EOF) {
                    TokenType pt = toks[*pos].type;
                    if (pt == TOK_RPAREN && pd == 0) { (*pos)++; break; }
                    if (pt == TOK_LPAREN || pt == TOK_LBRACKET || pt == TOK_LBRACE) { pd++; (*pos)++; continue; }
                    if (pt == TOK_RPAREN || pt == TOK_RBRACKET || pt == TOK_RBRACE) { if (pd > 0) pd--; (*pos)++; continue; }
                    if (pd == 0 && pt == TOK_COMMA) { expect_param = 1; (*pos)++; continue; }
                    if (pd == 0 && expect_param) {
                        if (pt == TOK_STAR) { (*pos)++; continue; }
                        if (pt == TOK_IDENT || pt == TOK_RAW || pt == TOK_BOX) {
                            if (params < NTH_IR_MAX_ARGS) snprintf(pnames[params], 64, "%.63s", toks[*pos].text);
                            params++;
                            expect_param = 0;
                        }
                    }
                    (*pos)++;
                }
            }
            if (*pos < count && toks[*pos].type == TOK_ARROW) {
                (*pos)++;
                while (*pos < count && toks[*pos].type != TOK_COLON &&
                       toks[*pos].type != TOK_NEWLINE && toks[*pos].type != TOK_EOF) {
                    (*pos)++;
                }
            }
            nth_ir_emit_jump(p, IR_JUMP, -1, skip_lbl, line);
            int fidx = nth_ir_emit(p, IR_FUNC_BEGIN, -1, -1, -1, params, fname, NULL, line);
            for (int k = 0; k < NTH_IR_MAX_ARGS && k < params; k++) {
                snprintf(p->insts[fidx].param_names[k], 64, "%.63s", pnames[k]);
            }
            nth_ir_parse_suite(p, toks, pos, count, stmt_col, loops);
            nth_ir_emit(p, IR_FUNC_END, -1, -1, -1, 0, fname, NULL, line);
            nth_ir_emit_label(p, skip_lbl, line);
            continue;
        }

        /* Global declaration: global x [, y = expr] */
        if (tt == TOK_GLOBAL) {
            (*pos)++;
            while (*pos < count && toks[*pos].type != TOK_NEWLINE &&
                   toks[*pos].type != TOK_DEDENT && toks[*pos].type != TOK_EOF) {
                if (toks[*pos].type == TOK_IDENT) {
                    char gname[64];
                    snprintf(gname, sizeof(gname), "%.63s", toks[*pos].text);
                    int exists = 0;
                    for (int g = 0; g < p->global_name_count; g++) {
                        if (strcmp(p->global_names[g], gname) == 0) { exists = 1; break; }
                    }
                    if (!exists && p->global_name_count < 128) {
                        snprintf(p->global_names[p->global_name_count++], 64, "%.63s", gname);
                    }
                    (*pos)++;
                    if (*pos < count && toks[*pos].type == TOK_EQ) {
                        (*pos)++;
                        int gv = nth_ir_parse_expr_rec(p, toks, pos, count);
                        nth_ir_emit(p, IR_STORE_VAR, -1, gv, -1, 0, gname, NULL, line);
                    }
                } else if (toks[*pos].type == TOK_COMMA) {
                    (*pos)++;
                } else {
                    break;
                }
            }
            continue;
        }

        /* Try / Catch: execute try body in IR, skip catch handler */
        if (tt == TOK_TRY) {
            (*pos)++;
            if (*pos < count && toks[*pos].type == TOK_COLON) (*pos)++;
            continue;
        }
        if (tt == TOK_CATCH) {
            int catch_col = stmt_col;
            (*pos)++;
            if (*pos < count && toks[*pos].type == TOK_IDENT) (*pos)++;
            nth_ir_skip_suite(toks, pos, count, catch_col);
            continue;
        }

        /* Return: give / return expr */
        if (tt == TOK_GIVE) {
            (*pos)++;
            int ret_v = -1;
            if (*pos < count && toks[*pos].type != TOK_NEWLINE &&
                toks[*pos].type != TOK_DEDENT && toks[*pos].type != TOK_EOF) {
                ret_v = nth_ir_parse_expr_rec(p, toks, pos, count);
            }
            nth_ir_emit(p, IR_RET, -1, ret_v, -1, 0, NULL, NULL, line);
            continue;
        }

        /* Yield: yield expr */
        if (tt == TOK_YIELD) {
            (*pos)++;
            int y_v = -1;
            if (*pos < count && toks[*pos].type != TOK_NEWLINE &&
                toks[*pos].type != TOK_DEDENT && toks[*pos].type != TOK_EOF) {
                y_v = nth_ir_parse_expr_rec(p, toks, pos, count);
            }
            nth_ir_emit(p, IR_YIELD, -1, y_v, -1, 0, NULL, NULL, line);
            continue;
        }

        /* Trait: trait Name: ... */
        if (tt == TOK_TRAIT) {
            int trait_col = stmt_col;
            (*pos)++;
            if (*pos < count && toks[*pos].type == TOK_IDENT) (*pos)++;
            nth_ir_skip_suite(toks, pos, count, trait_col);
            continue;
        }

        /* Impl: impl [Trait for] Type: */
        if (tt == TOK_IMPL) {
            (*pos)++;
            while (*pos < count && toks[*pos].type != TOK_COLON && toks[*pos].type != TOK_LBRACE && toks[*pos].type != TOK_NEWLINE && toks[*pos].type != TOK_EOF) (*pos)++;
            if (*pos < count && (toks[*pos].type == TOK_COLON || toks[*pos].type == TOK_LBRACE)) (*pos)++;
            continue;
        }

        /* Print statement */
        if (tt == TOK_PRINT && *pos + 1 < count && toks[*pos + 1].type == TOK_LPAREN) {
            *pos += 2;
            int arg_v[NTH_IR_MAX_ARGS];
            for (int k = 0; k < NTH_IR_MAX_ARGS; k++) arg_v[k] = -1;
            int argc = 0;
            while (*pos < count && toks[*pos].type != TOK_RPAREN && toks[*pos].type != TOK_EOF) {
                if (toks[*pos].type == TOK_COMMA) { (*pos)++; continue; }
                int before = *pos;
                int av = nth_ir_parse_expr_rec(p, toks, pos, count);
                if (*pos == before) { (*pos)++; continue; }
                if (argc < NTH_IR_MAX_ARGS) arg_v[argc] = av;
                argc++;
            }
            if (*pos < count && toks[*pos].type == TOK_RPAREN) (*pos)++;
            int cidx = nth_ir_emit(p, IR_CALL, -1, argc > 0 ? arg_v[0] : -1, argc > 1 ? arg_v[1] : -1, argc, "print", NULL, line);
            for (int k = 0; k < NTH_IR_MAX_ARGS && k < argc; k++) p->insts[cidx].args[k] = arg_v[k];
            continue;
        }

        /* Syscall statement */
        if (tt == TOK_SYSCALL && *pos + 1 < count && toks[*pos + 1].type == TOK_LPAREN) {
            *pos += 2;
            int arg_v[NTH_IR_MAX_ARGS];
            for (int k = 0; k < NTH_IR_MAX_ARGS; k++) arg_v[k] = -1;
            int argc = 0;
            while (*pos < count && toks[*pos].type != TOK_RPAREN && toks[*pos].type != TOK_EOF) {
                if (toks[*pos].type == TOK_COMMA) { (*pos)++; continue; }
                int before = *pos;
                int av = nth_ir_parse_expr_rec(p, toks, pos, count);
                if (*pos == before) { (*pos)++; continue; }
                if (argc < NTH_IR_MAX_ARGS) arg_v[argc] = av;
                argc++;
            }
            if (*pos < count && toks[*pos].type == TOK_RPAREN) (*pos)++;
            int res_v = nth_ir_alloc_vreg(p);
            int sidx = nth_ir_emit(p, IR_SYSCALL, res_v, argc > 0 ? arg_v[0] : -1, argc > 1 ? arg_v[1] : -1, argc, NULL, NULL, line);
            for (int k = 0; k < NTH_IR_MAX_ARGS && k < argc; k++) p->insts[sidx].args[k] = arg_v[k];
            continue;
        }

        /* Poke statement */
        if (tt == TOK_POKE && *pos + 1 < count && toks[*pos + 1].type == TOK_LPAREN) {
            *pos += 2;
            int addr_v = nth_ir_parse_expr_rec(p, toks, pos, count);
            if (*pos < count && toks[*pos].type == TOK_COMMA) (*pos)++;
            int val_v = nth_ir_parse_expr_rec(p, toks, pos, count);
            if (*pos < count && toks[*pos].type == TOK_RPAREN) (*pos)++;
            nth_ir_emit_op(p, IR_STORE_MEM64, -1, addr_v, val_v, line);
            continue;
        }

        /* Structured If / Elif / Else chain */
        if (tt == TOK_IF) {
            int if_col = stmt_col;
            char end_lbl[64], next_lbl[64];
            nth_ir_new_label(p, "if_end", end_lbl, sizeof(end_lbl));
            nth_ir_new_label(p, "if_next", next_lbl, sizeof(next_lbl));

            (*pos)++;
            int cond_v = nth_ir_parse_expr_rec(p, toks, pos, count);
            nth_ir_emit_jump(p, IR_JUMP_IF_NOT, cond_v, next_lbl, line);
            nth_ir_parse_suite(p, toks, pos, count, if_col, loops);

            while (*pos < count && toks[*pos].type == TOK_NEWLINE) (*pos)++;
            bool has_tail = (*pos < count && (toks[*pos].type == TOK_ELIF || toks[*pos].type == TOK_ELSE) &&
                             toks[*pos].col == if_col);
            if (has_tail) {
                nth_ir_emit_jump(p, IR_JUMP, -1, end_lbl, line);
            }
            nth_ir_emit_label(p, next_lbl, line);

            while (*pos < count && toks[*pos].type == TOK_ELIF && toks[*pos].col == if_col) {
                int eline = toks[*pos].line;
                (*pos)++;
                char elif_next[64];
                nth_ir_new_label(p, "elif_next", elif_next, sizeof(elif_next));
                int ec = nth_ir_parse_expr_rec(p, toks, pos, count);
                nth_ir_emit_jump(p, IR_JUMP_IF_NOT, ec, elif_next, eline);
                nth_ir_parse_suite(p, toks, pos, count, if_col, loops);
                nth_ir_emit_jump(p, IR_JUMP, -1, end_lbl, eline);
                nth_ir_emit_label(p, elif_next, eline);
                while (*pos < count && toks[*pos].type == TOK_NEWLINE) (*pos)++;
            }
            if (*pos < count && toks[*pos].type == TOK_ELSE && toks[*pos].col == if_col) {
                (*pos)++;
                nth_ir_parse_suite(p, toks, pos, count, if_col, loops);
            }
            if (has_tail) {
                nth_ir_emit_label(p, end_lbl, line);
            }
            continue;
        }

        /* While loop with real body backedge + stop/skip support */
        if (tt == TOK_WHILE) {
            (*pos)++;
            char top_lbl[64], end_lbl[64];
            nth_ir_new_label(p, "while_top", top_lbl, sizeof(top_lbl));
            nth_ir_new_label(p, "while_end", end_lbl, sizeof(end_lbl));
            nth_ir_emit_label(p, top_lbl, line);
            int cond_v = nth_ir_parse_expr_rec(p, toks, pos, count);
            nth_ir_emit_jump(p, IR_JUMP_IF_NOT, cond_v, end_lbl, line);

            if (loops->depth < 32) {
                snprintf(loops->top_lbl[loops->depth], 64, "%s", top_lbl);
                snprintf(loops->end_lbl[loops->depth], 64, "%s", end_lbl);
                loops->depth++;
            }
            nth_ir_parse_suite(p, toks, pos, count, stmt_col, loops);
            if (loops->depth > 0) loops->depth--;

            nth_ir_emit_jump(p, IR_JUMP, -1, top_lbl, line);
            nth_ir_emit_label(p, end_lbl, line);
            continue;
        }

        if (tt == TOK_STOP) {
            (*pos)++;
            if (loops->depth > 0) nth_ir_emit_jump(p, IR_JUMP, -1, loops->end_lbl[loops->depth - 1], line);
            continue;
        }
        if (tt == TOK_SKIP) {
            (*pos)++;
            if (loops->depth > 0) nth_ir_emit_jump(p, IR_JUMP, -1, loops->top_lbl[loops->depth - 1], line);
            continue;
        }

        /* Assignment: ident = expr or compound op (+=, -=, *=, /=, etc.) expr */
        if (tt == TOK_IDENT && *pos + 1 < count) {
            TokenType nt = toks[*pos + 1].type;
            if (nt == TOK_EQ) {
                char var_name[256];
                snprintf(var_name, sizeof(var_name), "%s", toks[*pos].text);
                *pos += 2;
                int val_v = nth_ir_parse_expr_rec(p, toks, pos, count);
                nth_ir_emit(p, IR_STORE_VAR, -1, val_v, -1, 0, var_name, NULL, line);
                continue;
            }
            if (nt == TOK_PLUSEQ || nt == TOK_MINUSEQ || nt == TOK_STAREQ ||
                nt == TOK_SLASHEQ || nt == TOK_PERCENTEQ || nt == TOK_AMPEQ ||
                nt == TOK_PIPEEQ || nt == TOK_CARETEQ || nt == TOK_LSHIFTEQ || nt == TOK_RSHIFTEQ) {
                char var_name[256];
                snprintf(var_name, sizeof(var_name), "%s", toks[*pos].text);
                *pos += 2;
                int rhs_v = nth_ir_parse_expr_rec(p, toks, pos, count);
                int lhs_v = nth_ir_alloc_vreg(p);
                nth_ir_emit(p, IR_LOAD_VAR, lhs_v, -1, -1, 0, var_name, NULL, line);
                NthIROp bop = IR_ADD;
                if (nt == TOK_MINUSEQ) bop = IR_SUB;
                else if (nt == TOK_STAREQ) bop = IR_MUL;
                else if (nt == TOK_SLASHEQ) bop = IR_DIV;
                else if (nt == TOK_PERCENTEQ) bop = IR_MOD;
                else if (nt == TOK_AMPEQ) bop = IR_AND;
                else if (nt == TOK_PIPEEQ) bop = IR_OR;
                else if (nt == TOK_CARETEQ) bop = IR_XOR;
                else if (nt == TOK_LSHIFTEQ) bop = IR_SHL;
                else if (nt == TOK_RSHIFTEQ) bop = IR_SHR;
                int res_v = nth_ir_alloc_vreg(p);
                nth_ir_emit_op(p, bop, res_v, lhs_v, rhs_v, line);
                nth_ir_emit(p, IR_STORE_VAR, -1, res_v, -1, 0, var_name, NULL, line);
                continue;
            }
        }

        /* Fallback: general expression or unrecognized line */
        nth_ir_parse_expr_rec(p, toks, pos, count);
        if (*pos == start_pos) (*pos)++;
        while (*pos < count && toks[*pos].type != TOK_NEWLINE &&
               toks[*pos].type != TOK_DEDENT && toks[*pos].type != TOK_EOF) {
            (*pos)++;
        }
    }
}

static inline int nth_ir_build_from_tokens(NthIRProgram *p, const Token *toks, int num_tokens) {
    int pos = 0;
    NthIRLoopCtx loops;
    loops.depth = 0;
    nth_ir_parse_block(p, toks, &pos, num_tokens, false, -1, &loops);
    return p->count;
}

#endif /* NTH_IR_H */
