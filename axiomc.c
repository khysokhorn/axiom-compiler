/*
 * Axiom 0.9 bootstrap compiler: a deliberately small native C implementation.
 * Produces Linux x86-64 ELF programs by encoding opcodes DIRECTLY, without
 * emitting C, LLVM IR, or textual assembly for Axiom source programs.
 * Intended for teaching, not for executing untrusted input safely.
 */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <math.h>
#include <sys/stat.h>

#define MAX_CODE 1048576
#define MAX_VARS 256
#define MAX_ARRAY_TOTAL 4096
#define MAX_ARRAY_LENGTH 1024
#define MAX_DIMS 3
#define STACK_BYTES (MAX_VARS*8 + MAX_ARRAY_TOTAL*4)
#define CODE_OFFSET 4096
#define BASE_ADDR 0x400000ULL

typedef enum { TK_EOF, TK_IDENT, TK_NUMBER, TK_FLOAT, TK_SYM } TokenKind;
typedef enum { TYPE_U32, TYPE_F64, TYPE_PTR } ValueType;
typedef struct { TokenKind kind; char text[128]; uint32_t num; double f64; int line; } Token;
typedef struct { char name[128]; int offset; int is_array; uint32_t length; uint32_t dims[MAX_DIMS]; int ndim; ValueType type; } Var;
static const char *source;
static size_t at;
static int line_no=1;
static Token tok;
static uint8_t code[MAX_CODE];
static size_t clen=0;
static Var vars[MAX_VARS];
static int nvars=0;
static uint32_t array_used_bytes=0;
static int jump_count=0;
static int writes[MAX_VARS];
static int reads[MAX_VARS];
static int last_statement_was_increment=0;
static int last_assigned=-1, last_increment=0;
static int allow_stdout=0, allow_argv=0;
static const char *in_path;
/* Functions currently accept exactly one scalar parameter and return a scalar.
   Native System V AMD64 ABI: u32 in edi/eax; f64 in xmm0.
   Function locals are stack-frame relative and cannot alias main variables. */
typedef struct {char name[128]; ValueType param_type[2], result_type; int arity; uint32_t param_dims[2][MAX_DIMS]; int param_rank[2]; ValueType element[2]; size_t entry;} Function;
static Function functions[64];
static int function_count=0, active_function=-1;
static char parameter_name[2][128];
/* Immutable scalar function locals, stored at rbp-24, -32, ... */
#define MAX_FN_LOCALS 64
#define FN_FRAME_BYTES ((16 + 8 * MAX_FN_LOCALS + 15) & ~15)
static struct {char name[128]; ValueType type;} fn_locals[MAX_FN_LOCALS];
static int fn_local_count=0;



static void fail(const char *msg) {
  fprintf(stderr,"axiomc: %s:%d: %s (near '%s')\n",in_path?in_path:"<input>",tok.line,msg,tok.text);
  exit(1);
}
static void next(void) {
  while(source[at]) {
    if(isspace((unsigned char)source[at])) { if(source[at]=='\n') line_no++; at++; continue; }
    if(source[at]=='/'&&source[at+1]=='/') { while(source[at]&&source[at]!='\n') at++; continue; }
    break;
  }
  tok.line=line_no; tok.text[0]=0; tok.num=0; tok.f64=0.0;
  if(!source[at]) {tok.kind=TK_EOF; strcpy(tok.text,"<eof>");return;}
  size_t s=at;
  if(isalpha((unsigned char)source[at])||source[at]=='_') {
    at++; while(isalnum((unsigned char)source[at])||source[at]=='_') at++;
    tok.kind=TK_IDENT;
  } else if(isdigit((unsigned char)source[at])) {
    at++; while(isdigit((unsigned char)source[at])) at++;
    tok.kind=TK_NUMBER;
    if(source[at]=='.' && isdigit((unsigned char)source[at+1])) {
      tok.kind=TK_FLOAT;
      at++; while(isdigit((unsigned char)source[at])) at++;
    }
    if(source[at]=='e'||source[at]=='E') {
      size_t k=at+1;
      if(source[k]=='+'||source[k]=='-')k++;
      if(isdigit((unsigned char)source[k])) {
        tok.kind=TK_FLOAT;
        at=k+1;while(isdigit((unsigned char)source[at]))at++;
      }
    }
  } else {
    tok.kind=TK_SYM;
    if((source[at]=='<'||source[at]=='>')&&source[at+1]==source[at])at+=2;
    else at++;
  }
  size_t len=at-s;
  if(len>=sizeof(tok.text))fail("token too long");
  memcpy(tok.text,source+s,len); tok.text[len]=0;
  if(tok.kind==TK_NUMBER) {
    errno=0;
    char *end=NULL;
    unsigned long long n=strtoull(tok.text,&end,10);
    if(errno || !end || *end || n>UINT32_MAX)fail("integer literal must fit u32");
    tok.num=(uint32_t)n;
  } else if(tok.kind==TK_FLOAT) {
    errno=0;
    char *end=NULL;
    tok.f64=strtod(tok.text,&end);
    if(errno || !end || *end || !isfinite(tok.f64))fail("floating literal must be finite f64");
  }
}
static int is(const char *s){return strcmp(tok.text,s)==0;}
static int take(const char *s) {if(is(s)){next();return 1;}return 0;}
static void expect(const char *s){if(!take(s)) {char msg[196];snprintf(msg,sizeof(msg),"expected '%s'",s);fail(msg);}}
static void identifier(char out[128]){
  if(tok.kind!=TK_IDENT) fail("expected identifier");
  strcpy(out,tok.text);next();
}
static void emit1(uint8_t b){if(clen>=MAX_CODE)fail("compiled program too large");code[clen++]=b;}
static void emit4(uint32_t w){for(int i=0;i<4;i++)emit1((uint8_t)(w>>(i*8)));}
static void emit8(uint64_t w){for(int i=0;i<8;i++)emit1((uint8_t)(w>>(i*8)));}
static void emitbytes(const uint8_t*b,size_t n){for(size_t i=0;i<n;i++)emit1(b[i]);}
#define EM(...) do {uint8_t b[]={__VA_ARGS__};emitbytes(b,sizeof(b));}while(0)
static size_t emit_jump(uint8_t opcode) {jump_count++;EM(0x0f,opcode);size_t p=clen;emit4(0);return p;}
static size_t emit_jmp(void) {jump_count++;emit1(0xe9);size_t p=clen;emit4(0);return p;}
static void patch(size_t disp_pos,size_t target){
  int64_t diff=(int64_t)target-(int64_t)(disp_pos+4);
  if(diff<INT32_MIN||diff>INT32_MAX)fail("jump distance out of range");
  uint32_t val=(uint32_t)(int32_t)diff;
  for(int i=0;i<4;i++)code[disp_pos+i]=(uint8_t)(val>>(i*8));
}
static int lookup(const char *name){for(int i=nvars-1;i>=0;i--)if(!strcmp(vars[i].name,name))return i;return -1;}
static int declare_var(const char *name){
  if(nvars==MAX_VARS)fail("too many variables");
  if(lookup(name)>=0)fail("duplicate variable");
  int idx=nvars++;
  strcpy(vars[idx].name,name);vars[idx].offset=8*(idx+1);
  vars[idx].is_array=0;vars[idx].length=0;vars[idx].ndim=0;
  memset(vars[idx].dims,0,sizeof(vars[idx].dims));vars[idx].type=TYPE_U32;
  return idx;
}
/* Axiom keeps up to the first six scalar u32 variables in dedicated
 * CPU registers for their entire lifetime, including through while loops.
 * Linux x86-64 syscalls clobber rcx/r11 so we do NOT allocate either.
 * Other variables retain the original stack allocation behavior.
 * This is a conservative home-register allocator, not SSA allocation.
 */
/* Arrays have fixed, validated row-major shapes. No dimensions or products
 * are inferred from data, and each access checks every source-level axis. */
static int declare_array(const char *name,const uint32_t dims[MAX_DIMS],int ndim,ValueType type){
  if(ndim<1||ndim>MAX_DIMS)fail("array rank must be 1..3");
  uint32_t bytes_per_element=type==TYPE_F64?8:4;
  uint32_t remaining=(MAX_ARRAY_TOTAL*4-array_used_bytes)/bytes_per_element;
  uint32_t length=1;
  for(int i=0;i<ndim;i++){
    if(dims[i]==0||dims[i]>MAX_ARRAY_LENGTH)fail("array dimension must be 1..1024");
    if(length>remaining/dims[i])fail("total array storage exceeded");
    length*=dims[i];
  }
  int idx=declare_var(name);
  array_used_bytes+=length*bytes_per_element;
  vars[idx].is_array=1;
  vars[idx].type=type;
  vars[idx].length=length;
  vars[idx].ndim=ndim;
  memcpy(vars[idx].dims,dims,sizeof(vars[idx].dims));
  vars[idx].offset=MAX_VARS*8+(int)array_used_bytes;
  return idx;
}
static const uint8_t home_registers[] = {0,1,2,5,6,7}; /* r8,r9,r10,r13,r14,r15 */
static int home_reg(int v){return v < (int)sizeof(home_registers) && !vars[v].is_array && vars[v].type==TYPE_U32 ? home_registers[v] : -1;}
static void load_var(int v){
  reads[v]++;
  int r=home_reg(v);
  if(r>=0) EM(0x41,0x8b,(uint8_t)(0xc0|r)); /* mov eax,r[8+low]d */
  else {EM(0x8b,0x85);emit4((uint32_t)(-vars[v].offset));}
}
static void store_var(int v){
  int r=home_reg(v);
  if(r>=0) EM(0x41,0x89,(uint8_t)(0xc0|r)); /* mov r[8+low]d,eax */
  else {EM(0x89,0x85);emit4((uint32_t)(-vars[v].offset));}
}
static void xor_reg_eax(int v){
  int r=home_reg(v);
  if(r<0)fail("internal: no register home");
  EM(0x41,0x31,(uint8_t)(0xc0|r)); /* xor rXd,eax */
}
static void inc_var(int v){
  int r=home_reg(v);
  if(r<0)fail("internal: no register home");
  EM(0x41,0xff,(uint8_t)(0xc0|r)); /* inc rXd */
}


/* Generate inline decimal argument parser: eax = u32(argv[index]). Input restricted
 * to nonnegative base-10 strings; compiler-generated code checks NULL pointer. */
static void emit_arg(unsigned index) {
  if(!allow_argv)fail("arg() requires supervisor capability 'argv'");
  if(index!=1 && index!=2)fail("prototype supports only arg(1) and arg(2)");
  /* r12 is original stack pointer from process entry. [r12+16] is argv[1]. */
  EM(0x49,0x8b,0xb4,0x24);emit4((index+1)*8); /* mov rsi,[r12+imm32] */
  EM(0x31,0xc0); /* xor eax,eax */
  EM(0x48,0x85,0xf6); /* test rsi,rsi */
  size_t noarg=emit_jump(0x84); /* jz end */
  size_t loop=clen;
  EM(0x0f,0xb6,0x16); /* movzx edx,byte [rsi] */
  EM(0x84,0xd2); /* test dl,dl */
  size_t done=emit_jump(0x84);
  EM(0x6b,0xc0,0x0a); /* imul eax,eax,10 */
  EM(0x83,0xea,0x30); /* sub edx,'0' */
  EM(0x01,0xd0); /* add eax,edx */
  EM(0x48,0xff,0xc6); /* inc rsi */
  patch(emit_jmp(),loop);
  patch(done,clen);patch(noarg,clen);
}

/* Parse into a typed expression tree before emitting code.
 * This enables genuinely semantic optimizations (no byte-pattern guesses).
 * Scalars are u32; indexed bounded u32 array reads are supported.
 */
typedef enum { N_IMM, N_FLOAT, N_VAR, N_INDEX, N_ARG, N_ADD, N_SUB, N_MUL, N_DIV,
               N_NEG, N_TO_U32, N_TO_F64, N_PARAM, N_ARRAY_ADDR, N_PARAM_INDEX, N_LOCAL, N_CALL, N_XOR, N_LT, N_FLT_LT, N_SHL, N_SHR } NodeKind;
typedef struct {NodeKind kind; ValueType type; uint32_t imm; double f64; int var, lhs, rhs; int function; int ndim; int indices[MAX_DIMS];} Expr;
#define MAX_EXPR 4096
static Expr expr_nodes[MAX_EXPR];
static int expr_count;
static int new_expr(Expr node){
  if(expr_count>=MAX_EXPR) fail("expression too complex");
  expr_nodes[expr_count]=node;
  return expr_count++;
}
static int precedence(void) {
  if(is("<"))return 10;
  if(is("^"))return 20;
  if(is("<<")||is(">>"))return 30;
  if(is("+")||is("-"))return 40;
  if(is("*")||is("/"))return 50;
  return -1;
}
static int parse_expr(int minprec);
/* The opening '[' has already been consumed. Enforce full-rank indexing:
 * a[i] for 1-D, a[i][j] for 2-D, a[i][j][k] for 3-D. */
typedef struct { int ndim; int indices[MAX_DIMS]; } IndexRef;
static IndexRef parse_index_ref(int v){
  IndexRef ref={0};
  do {
    if(ref.ndim>=MAX_DIMS)fail("too many array indices");
    int n=parse_expr(0);expect("]");
    if(expr_nodes[n].type!=TYPE_U32)fail("array index must be u32");
    ref.indices[ref.ndim++]=n;
  } while(take("["));
  if(ref.ndim!=vars[v].ndim)fail("array index rank does not match declaration");
  return ref;
}
static IndexRef parse_param_indices(int pi){
  IndexRef ref={0};
  do {
    if(ref.ndim>=MAX_DIMS)fail("too many array indices");
    int n=parse_expr(0);expect("]");
    if(expr_nodes[n].type!=TYPE_U32)fail("array index must be u32");
    ref.indices[ref.ndim++]=n;
  } while(take("["));
  if(ref.ndim!=functions[active_function].param_rank[pi])fail("array index rank mismatch");
  return ref;
}
static int parse_call_arg(int f,int i){
  if(functions[f].param_type[i]!=TYPE_PTR)return parse_expr(0);
  if(active_function>=0){
    if(tok.kind!=TK_IDENT)fail("expected array argument");
    Function *caller=&functions[active_function];
    for(int pi=0;pi<caller->arity;pi++)if(!strcmp(tok.text,parameter_name[pi])){
      if(caller->param_type[pi]!=TYPE_PTR || caller->param_rank[pi]!=functions[f].param_rank[i] || memcmp(caller->param_dims[pi],functions[f].param_dims[i],sizeof(caller->param_dims[pi])) || caller->element[pi]!=functions[f].element[i])
        fail("array argument shape or element type mismatch");
      next();return new_expr((Expr){.kind=N_PARAM,.type=TYPE_PTR,.imm=(uint32_t)pi});
    }
    fail("expected array parameter");
  }
  if(tok.kind!=TK_IDENT)fail("expected array argument");
  int v=lookup(tok.text);next();
  if(v<0 || !vars[v].is_array || vars[v].ndim!=functions[f].param_rank[i] ||
     memcmp(vars[v].dims,functions[f].param_dims[i],sizeof(vars[v].dims)) || vars[v].type!=functions[f].element[i])
    fail("array argument shape or element type mismatch");
  return new_expr((Expr){.kind=N_ARRAY_ADDR,.type=TYPE_PTR,.var=v});
}
static int parse_primary(void) {
  if(is("u32") || is("f64")){
    int to_float=is("f64");next();expect("(");
    int arg=parse_expr(0);expect(")");
    if(expr_nodes[arg].type==(to_float?TYPE_F64:TYPE_U32))return arg;
    return new_expr((Expr){.kind=to_float?N_TO_F64:N_TO_U32,
      .type=to_float?TYPE_F64:TYPE_U32,.lhs=arg});
  }
  if(take("-")) {
    int arg=parse_primary();
    if(expr_nodes[arg].type!=TYPE_F64)fail("unary minus requires f64");
    return new_expr((Expr){.kind=N_NEG,.type=TYPE_F64,.lhs=arg});
  }
  if(tok.kind==TK_FLOAT){
    double d=tok.f64;next();
    return new_expr((Expr){.kind=N_FLOAT,.type=TYPE_F64,.f64=d});
  }
  if(tok.kind==TK_NUMBER){
    uint32_t n=tok.num; next();
    return new_expr((Expr){.kind=N_IMM,.imm=n});
  }
  if(take("(")){int n=parse_expr(0);expect(")");return n;}
  if(is("arg")){
    next();expect("(");
    if(tok.kind!=TK_NUMBER)fail("arg() index must be an integer literal");
    uint32_t i=tok.num;next();expect(")");
    if(i!=1 && i!=2)fail("prototype supports only arg(1) and arg(2)");
    if(!allow_argv)fail("arg() requires supervisor capability 'argv'");
    return new_expr((Expr){.kind=N_ARG,.imm=i});
  }
  if(tok.kind==TK_IDENT){
    if(active_function>=0){
      for(int pi=0;pi<functions[active_function].arity;pi++)if(!strcmp(tok.text,parameter_name[pi])){
        ValueType t=functions[active_function].param_type[pi];
        next();
        if(t==TYPE_PTR && take("[")){
          IndexRef ref=parse_param_indices(pi);
          Expr e={.kind=N_PARAM_INDEX,.type=functions[active_function].element[pi],.imm=(uint32_t)pi,.ndim=ref.ndim};
          memcpy(e.indices,ref.indices,sizeof(e.indices));return new_expr(e);
        }
        if(t==TYPE_PTR)fail("array parameter must be indexed");
        return new_expr((Expr){.kind=N_PARAM,.type=t,.imm=(uint32_t)pi});
      }
    }
    if(active_function>=0){
      for(int li=0;li<fn_local_count;li++)if(!strcmp(tok.text,fn_locals[li].name)){
        ValueType t=fn_locals[li].type;next();
        return new_expr((Expr){.kind=N_LOCAL,.type=t,.imm=(uint32_t)li});
      }
    }
    for(int f=0;f<function_count;f++)if(!strcmp(tok.text,functions[f].name)){
      next();expect("(");int a=-1;
      if(functions[f].arity){a=parse_call_arg(f,0);
        if(expr_nodes[a].type!=functions[f].param_type[0])fail("function argument type mismatch");
        if(functions[f].arity==2){expect(",");int b=parse_call_arg(f,1);
          if(expr_nodes[b].type!=functions[f].param_type[1])fail("second argument type mismatch");
          /* A call node uses rhs for its optional second argument. */
          expect(")");return new_expr((Expr){.kind=N_CALL,.type=functions[f].result_type,.lhs=a,.rhs=b,.function=f});}
        expect(")");}
      else expect(")");
      return new_expr((Expr){.kind=N_CALL,.type=functions[f].result_type,.lhs=a,.function=f});
    }
    if(active_function>=0)fail("functions may reference only their parameter");
    int v=lookup(tok.text);
    if(v<0)fail("unknown variable");
    next();
    if(take("[")){
      if(!vars[v].is_array)fail("cannot index scalar variable");
      IndexRef ref=parse_index_ref(v);
      Expr e={.kind=N_INDEX,.type=vars[v].type,.var=v,.ndim=ref.ndim};
      memcpy(e.indices,ref.indices,sizeof(ref.indices));
      return new_expr(e);
    }
    if(vars[v].is_array)fail("array value must be indexed");
    return new_expr((Expr){.kind=N_VAR,.type=vars[v].type,.var=v});
  }
  fail("expected u32 expression");return -1;
}
static int parse_expr(int minprec){
  int lhs=parse_primary();
  while(precedence()>=minprec){
    char op[4];strcpy(op,tok.text);int prec=precedence();next();
    int rhs=parse_expr(prec+1);
    ValueType a=expr_nodes[lhs].type, b=expr_nodes[rhs].type;
    if(a!=b)fail("mixed u32/f64 arithmetic requires an explicit conversion (not implemented)");
    NodeKind kind;
    ValueType result=a;
    if(!strcmp(op,"+"))kind=N_ADD;
    else if(!strcmp(op,"-"))kind=N_SUB;
    else if(!strcmp(op,"*"))kind=N_MUL;
    else if(!strcmp(op,"/"))kind=N_DIV;
    else if(!strcmp(op,"<")){kind=a==TYPE_F64?N_FLT_LT:N_LT;result=TYPE_U32;}
    else if(!strcmp(op,"^"))kind=N_XOR;
    else if(!strcmp(op,"<<"))kind=N_SHL;
    else kind=N_SHR;
    if(a==TYPE_U32 && (kind==N_SUB||kind==N_MUL||kind==N_DIV))
      fail("operator currently requires f64 operands");
    if(a==TYPE_F64 && (kind==N_XOR||kind==N_SHL||kind==N_SHR))
      fail("bitwise and shift operators require u32 operands");
    lhs=new_expr((Expr){.kind=kind,.type=result,.lhs=lhs,.rhs=rhs});
  }
  return lhs;
}
static uint32_t const_value(int n){return expr_nodes[n].imm;}
static int is_const(int n){return expr_nodes[n].kind==N_IMM;}
/* Preserve u32 wraparound, as in the language specification. */
static int const_fold(int n,uint32_t *out){
  Expr *e=&expr_nodes[n];
  if(e->kind==N_IMM){*out=e->imm;return 1;}
  if(e->type!=TYPE_U32 || e->kind==N_FLT_LT || e->kind==N_NEG ||
     e->kind==N_VAR||e->kind==N_INDEX||e->kind==N_ARG||e->kind==N_PARAM||e->kind==N_PARAM_INDEX||e->kind==N_ARRAY_ADDR||e->kind==N_LOCAL||e->kind==N_CALL)return 0;
  uint32_t a,b;
  if(!const_fold(e->lhs,&a)||!const_fold(e->rhs,&b))return 0;
  switch(e->kind){
  case N_ADD:*out=a+b;return 1;
  case N_XOR:*out=a^b;return 1;
  case N_LT:*out=(uint32_t)(a<b);return 1;
  case N_SHL:*out=a<<(b&31);return 1;
  case N_SHR:*out=a>>(b&31);return 1;
  default:return 0;
  }
}
/* Bounds violations exit with status 3; no undefined memory access. */
static void emit_bounds_check(uint32_t length,int in_ecx){
  if(in_ecx){EM(0x81,0xf9);emit4(length);} /* cmp ecx,len */
  else {EM(0x3d);emit4(length);}           /* cmp eax,len */
  size_t safe=emit_jump(0x82);            /* jb safe (unsigned) */
  EM(0xb8,0x3c,0x00,0x00,0x00);           /* mov eax,60 */
  EM(0xbf,0x03,0x00,0x00,0x00);           /* mov edi,3 */
  EM(0x0f,0x05);                          /* syscall exit(3) */
  patch(safe,clen);
}
/* eax <- checked row-major linear element offset.
 * Flatten (((i * D1) + j) * D2) + k, checking each axis separately.
 * Intermediate products cannot overflow: declaration bounds the product to
 * the fixed stack allocation. rax is saved across each subscript expression. */
static void emit_expr(int n);
static void emit_shape_offset(const uint32_t dims[MAX_DIMS],const int indices[MAX_DIMS],int ndim){
  emit_expr(indices[0]);
  emit_bounds_check(dims[0],0);
  for(int i=1;i<ndim;i++){
    emit1(0x50); /* push rax: preserve the partial row-major offset */
    emit_expr(indices[i]);
    emit_bounds_check(dims[i],0);
    emit1(0x59); /* pop rcx: prior offset */
    EM(0x69,0xc9);emit4(dims[i]); /* imul ecx,ecx,dim */
    EM(0x01,0xc8); /* add eax,ecx */
  }
}
static void emit_index_offset(int v,const int indices[MAX_DIMS],int ndim){
  if(ndim!=vars[v].ndim)fail("internal: array rank mismatch");
  emit_shape_offset(vars[v].dims,indices,ndim);
}
static void emit_array_zero(int v){
  EM(0x48,0x8d,0xbd);emit4((uint32_t)-vars[v].offset); /* lea rdi,[rbp-offset] */
  emit1(0xb9);emit4(vars[v].length); /* mov ecx,len */
  EM(0x31,0xc0);                    /* xor eax,eax */
  if(vars[v].type==TYPE_F64)EM(0xf3,0x48,0xab); /* rep stosq */
  else EM(0xf3,0xab);                         /* rep stosd */
}
/* IEEE-754 binary64 operations: xmm0 holds the result. All f64 scalar homes
 * use eight-byte stack slots. SSE2 is mandatory on the x86-64 target.
 * Subexpressions spill to the machine stack; this also handles nesting.
 */
static void emit_expr(int n); /* u32 index expressions may be used in f64 array access */
static void load_f64(int v){
  if(vars[v].is_array||vars[v].type!=TYPE_F64)fail("internal: invalid f64 load");
  EM(0xf2,0x0f,0x10,0x85);emit4((uint32_t)-vars[v].offset); /* movsd xmm0,[rbp-offset] */
}
static void store_f64(int v){
  if(vars[v].is_array||vars[v].type!=TYPE_F64)fail("internal: invalid f64 store");
  EM(0xf2,0x0f,0x11,0x85);emit4((uint32_t)-vars[v].offset); /* movsd [rbp-offset],xmm0 */
}
static void emit_f64_expr(int n);
static void emit_call_arg(int n,ValueType t){
  if(t==TYPE_PTR){
    Expr *e=&expr_nodes[n];
    if(e->kind==N_PARAM)EM(0x48,0x8b,0x45,(uint8_t)(-8-8*(int)e->imm));
    else {EM(0x48,0x8d,0x85);emit4((uint32_t)-vars[e->var].offset);}
  }
  else if(t==TYPE_F64)emit_f64_expr(n);else emit_expr(n);
}
static void emit_param_index(Expr *e){
  emit_shape_offset(functions[active_function].param_dims[e->imm],e->indices,e->ndim);
  EM(0x48,0x8b,0x4d,(uint8_t)(-8-8*(int)e->imm));
  if(e->type==TYPE_F64)EM(0xf2,0x0f,0x10,0x04,0xc1);
  else EM(0x8b,0x04,0x81);
}
static void emit_f64_expr(int n){
  Expr *e=&expr_nodes[n];
  if(e->type!=TYPE_F64)fail("internal: non-f64 expression in f64 codegen");
  if(e->kind==N_TO_F64){
    emit_expr(e->lhs);
    EM(0x89,0xc0); /* 32-bit eax writes zero-extend into rax */
    EM(0xf2,0x48,0x0f,0x2a,0xc0); /* cvtsi2sd xmm0,rax */
    return;
  }
  if(e->kind==N_FLOAT){
    uint64_t bits;memcpy(&bits,&e->f64,sizeof(bits));
    EM(0x48,0xb8);emit8(bits); /* movabs rax, bits */
    EM(0x66,0x48,0x0f,0x6e,0xc0); /* movq xmm0,rax */
    return;
  }
  if(e->kind==N_LOCAL){EM(0xf2,0x0f,0x10,0x85);emit4((uint32_t)(-24-8*(int)e->imm));return;}
  if(e->kind==N_PARAM_INDEX){emit_param_index(e);return;}
  if(e->kind==N_PARAM){if(e->imm)EM(0xf2,0x0f,0x10,0x45,0xf0);else EM(0xf2,0x0f,0x10,0x45,0xf8);return;} /* movsd xmm0,[rbp-8/-16] */
  if(e->kind==N_CALL){
    if(functions[e->function].arity){
      ValueType t0=functions[e->function].param_type[0];
      emit_call_arg(e->lhs,t0);
      if(functions[e->function].arity==2){
        ValueType t1=functions[e->function].param_type[1];
        EM(0x48,0x83,0xec,0x10); /* 16-byte spill preserves stack alignment */
        if(t0==TYPE_F64)EM(0xf2,0x0f,0x11,0x04,0x24); /* [rsp] = xmm0 */
        else if(t0==TYPE_PTR)EM(0x48,0x89,0x04,0x24);
        else EM(0x89,0x04,0x24); /* [rsp] = eax */
        emit_call_arg(e->rhs,t1);
        if(t1==TYPE_F64 && t0==TYPE_F64)EM(0x66,0x0f,0x28,0xc8); /* xmm1=xmm0 */
        if(t1!=TYPE_F64){
          if(t1==TYPE_PTR)emit1(0x48);
          if(t0!=TYPE_F64)EM(0x89,0xc6); /* esi=eax */
          else EM(0x89,0xc7); /* edi=eax; first f64 remains in spill */
        }
        if(t0==TYPE_F64)EM(0xf2,0x0f,0x10,0x04,0x24); /* restore xmm0 */
        else if(t0==TYPE_PTR)EM(0x48,0x8b,0x3c,0x24);
        else EM(0x8b,0x3c,0x24); /* restore edi */
        EM(0x48,0x83,0xc4,0x10);
      } else if(t0==TYPE_PTR)EM(0x48,0x89,0xc7);
      else if(t0==TYPE_U32)EM(0x89,0xc7);
    }
    EM(0x41,0x50,0x41,0x51,0x41,0x52,0x41,0x55,0x41,0x56,0x41,0x57);
    EM(0x53,0x48,0x89,0xe3,0x48,0x83,0xe4,0xf0); /* save rbx; align rsp */
    emit1(0xe8);size_t disp=clen;emit4(0);patch(disp,functions[e->function].entry);
    EM(0x48,0x89,0xdc,0x5b); /* restore rsp and rbx */
    EM(0x41,0x5f,0x41,0x5e,0x41,0x5d,0x41,0x5a,0x41,0x59,0x41,0x58);
    return;
  }
  if(e->kind==N_VAR){load_f64(e->var);return;}
  if(e->kind==N_INDEX){
    emit_index_offset(e->var,e->indices,e->ndim);
    EM(0xf2,0x0f,0x10,0x84,0xc5);emit4((uint32_t)-vars[e->var].offset);
    /* movsd xmm0,[rbp+rax*8-offset] */
    return;
  }
  if(e->kind==N_NEG){
    emit_f64_expr(e->lhs);
    EM(0x48,0xb8);emit8(UINT64_C(0x8000000000000000));
    EM(0x66,0x48,0x0f,0x6e,0xc8); /* movq xmm1,rax */
    EM(0x66,0x0f,0x57,0xc1); /* xorpd xmm0,xmm1; flip sign bit */
    return;
  }
  if(e->kind!=N_ADD && e->kind!=N_SUB && e->kind!=N_MUL && e->kind!=N_DIV)
    fail("internal: unsupported f64 node");
  emit_f64_expr(e->lhs);
  EM(0x48,0x83,0xec,0x08); /* sub rsp,8 */
  EM(0xf2,0x0f,0x11,0x04,0x24); /* movsd [rsp],xmm0 */
  emit_f64_expr(e->rhs);
  EM(0x66,0x0f,0x28,0xc8); /* movapd xmm1,xmm0 */
  EM(0xf2,0x0f,0x10,0x04,0x24); /* movsd xmm0,[rsp] */
  EM(0x48,0x83,0xc4,0x08); /* add rsp,8 */
  EM(0xf2,0x0f,(uint8_t)(e->kind==N_ADD?0x58:e->kind==N_SUB?0x5c:e->kind==N_MUL?0x59:0x5e),0xc1);
}
static void emit_expr(int n){
  Expr *e=&expr_nodes[n];
  if(e->type!=TYPE_U32)fail("internal: expected u32 expression");
  if(e->kind==N_TO_U32){
    emit_f64_expr(e->lhs);
    /* Reject NaN, negative values and values >= 2^32 before conversion.
       -0.0 is accepted; truncation is toward zero. */
    EM(0x66,0x0f,0x57,0xc9); /* xorpd xmm1,xmm1 (zero) */
    EM(0x66,0x0f,0x2e,0xc1); /* ucomisd xmm0,xmm1 */
    size_t bad_nan=emit_jump(0x8a); /* jp invalid */
    size_t bad_negative=emit_jump(0x82); /* jb invalid */
    EM(0x48,0xb8);emit8(UINT64_C(0x41f0000000000000)); /* 4294967296.0 */
    EM(0x66,0x48,0x0f,0x6e,0xc8); /* movq xmm1,rax */
    EM(0x66,0x0f,0x2e,0xc1); /* ucomisd xmm0,xmm1 */
    size_t bad_high=emit_jump(0x83); /* jae invalid */
    EM(0xf2,0x48,0x0f,0x2c,0xc0); /* cvttsd2si rax,xmm0 */
    size_t good=emit_jmp();
    size_t invalid=clen;
    patch(bad_nan,invalid);patch(bad_negative,invalid);patch(bad_high,invalid);
    EM(0xb8,0x3c,0x00,0x00,0x00); /* exit(3) */
    EM(0xbf,0x03,0x00,0x00,0x00);
    EM(0x0f,0x05);
    patch(good,clen);
    return;
  }
  if(e->kind==N_FLT_LT){
    emit_f64_expr(e->lhs);
    EM(0x48,0x83,0xec,0x08);
    EM(0xf2,0x0f,0x11,0x04,0x24); /* save left f64 */
    emit_f64_expr(e->rhs);
    EM(0x66,0x0f,0x28,0xc8); /* xmm1=right */
    EM(0xf2,0x0f,0x10,0x04,0x24); /* xmm0=left */
    EM(0x48,0x83,0xc4,0x08);
    EM(0x66,0x0f,0x2e,0xc1); /* ucomisd xmm0,xmm1 */
    EM(0x0f,0x92,0xc0); /* setb al */
    EM(0x0f,0x9b,0xc2); /* setnp dl; NaN must compare false */
    EM(0x20,0xd0); /* and al,dl */
    EM(0x0f,0xb6,0xc0); /* movzx eax,al */
    return;
  }
  uint32_t folded;
  if(const_fold(n,&folded)){emit1(0xb8);emit4(folded);return;}
  if(e->kind==N_LOCAL){EM(0x8b,0x85);emit4((uint32_t)(-24-8*(int)e->imm));return;}
  if(e->kind==N_PARAM_INDEX){emit_param_index(e);return;}
  if(e->kind==N_PARAM){if(e->imm)EM(0x8b,0x45,0xf0);else EM(0x8b,0x45,0xf8);return;} /* mov eax,[rbp-8] */
  if(e->kind==N_CALL){
    if(functions[e->function].arity){
      ValueType t0=functions[e->function].param_type[0];
      emit_call_arg(e->lhs,t0);
      if(functions[e->function].arity==2){
        ValueType t1=functions[e->function].param_type[1];
        EM(0x48,0x83,0xec,0x10); /* 16-byte spill preserves stack alignment */
        if(t0==TYPE_F64)EM(0xf2,0x0f,0x11,0x04,0x24); /* [rsp] = xmm0 */
        else if(t0==TYPE_PTR)EM(0x48,0x89,0x04,0x24);
        else EM(0x89,0x04,0x24); /* [rsp] = eax */
        emit_call_arg(e->rhs,t1);
        if(t1==TYPE_F64 && t0==TYPE_F64)EM(0x66,0x0f,0x28,0xc8); /* xmm1=xmm0 */
        if(t1!=TYPE_F64){
          if(t1==TYPE_PTR)emit1(0x48);
          if(t0!=TYPE_F64)EM(0x89,0xc6); /* esi=eax */
          else EM(0x89,0xc7); /* edi=eax; first f64 remains in spill */
        }
        if(t0==TYPE_F64)EM(0xf2,0x0f,0x10,0x04,0x24); /* restore xmm0 */
        else if(t0==TYPE_PTR)EM(0x48,0x8b,0x3c,0x24);
        else EM(0x8b,0x3c,0x24); /* restore edi */
        EM(0x48,0x83,0xc4,0x10);
      } else if(t0==TYPE_PTR)EM(0x48,0x89,0xc7);
      else if(t0==TYPE_U32)EM(0x89,0xc7);
    }
    EM(0x41,0x50,0x41,0x51,0x41,0x52,0x41,0x55,0x41,0x56,0x41,0x57);
    EM(0x53,0x48,0x89,0xe3,0x48,0x83,0xe4,0xf0);
    emit1(0xe8);size_t disp=clen;emit4(0);patch(disp,functions[e->function].entry);
    EM(0x48,0x89,0xdc,0x5b);
    EM(0x41,0x5f,0x41,0x5e,0x41,0x5d,0x41,0x5a,0x41,0x59,0x41,0x58);
    return;
  }
  if(e->kind==N_VAR){load_var(e->var);return;}
  if(e->kind==N_INDEX){
    emit_index_offset(e->var,e->indices,e->ndim);
    EM(0x8b,0x84,0x85);emit4((uint32_t)-vars[e->var].offset); /* mov eax,[rbp+rax*4-offset] */
    return;
  }
  if(e->kind==N_ARG){emit_arg(e->imm);return;}
  /* Immediate shifts avoid the push/pop exchange and variable shift setup. */
  if((e->kind==N_SHL||e->kind==N_SHR)&&is_const(e->rhs)){
    emit_expr(e->lhs);
    if((const_value(e->rhs)&31)!=0){
      EM(0xc1,(uint8_t)(e->kind==N_SHL ? 0xe0 : 0xe8),(uint8_t)(const_value(e->rhs)&31));
    }
    return;
  }
  /* Right-side immediates can be encoded in arithmetic opcodes directly. */
  if((e->kind==N_ADD||e->kind==N_XOR)&&is_const(e->rhs)){
    emit_expr(e->lhs);
    emit1(e->kind==N_ADD ? 0x05 : 0x35);
    emit4(const_value(e->rhs));
    return;
  }
  emit_expr(e->lhs);emit1(0x50); /* push left */
  emit_expr(e->rhs);emit1(0x59); /* pop rcx */
  if(e->kind==N_ADD)EM(0x01,0xc8);
  else if(e->kind==N_XOR)EM(0x31,0xc8);
  else if(e->kind==N_LT){
    EM(0x39,0xc1); /* cmp ecx,eax */
    EM(0x0f,0x92,0xc0); /* setb al */
    EM(0x0f,0xb6,0xc0); /* movzx eax,al */
  } else if(e->kind==N_SHL||e->kind==N_SHR){
    EM(0x89,0xc2);EM(0x89,0xc8);EM(0x89,0xd1);
    if(e->kind==N_SHL)EM(0xd3,0xe0);
    else EM(0xd3,0xe8);
  }
}
static int expression_tree(void){
  expr_count=0;return parse_expr(0);
}
/* Dedicated code generation for common unsigned integer loop operations.
 * Requires AST structural equivalence; never guesses based on raw source text.
 */
static int emit_fast_assignment(int v,int root){
  Expr *e=&expr_nodes[root];
  if(vars[v].type!=TYPE_U32||home_reg(v)<0)return 0;
  if(e->kind==N_ADD && expr_nodes[e->lhs].kind==N_VAR &&
     expr_nodes[e->lhs].var==v && expr_nodes[e->rhs].kind==N_IMM &&
     expr_nodes[e->rhs].imm==1){inc_var(v);return 1;}
  if(e->kind==N_XOR && expr_nodes[e->lhs].kind==N_VAR &&
     expr_nodes[e->lhs].var==v){
    Expr *shift=&expr_nodes[e->rhs];
    if((shift->kind==N_SHL||shift->kind==N_SHR) &&
       expr_nodes[shift->lhs].kind==N_VAR && expr_nodes[shift->lhs].var==v &&
       expr_nodes[shift->rhs].kind==N_IMM){
      uint32_t amount=expr_nodes[shift->rhs].imm&31;
      if(amount==0)return 0; /* general generator handles x ^ x */
      load_var(v);
      EM(0xc1,(uint8_t)(shift->kind==N_SHL?0xe0:0xe8),(uint8_t)amount);
      xor_reg_eax(v);
      return 1;
    }
  }
  return 0;
}
/* while variable < variable: direct unsigned reg compare + jae */
static int emit_fast_condition(int root,size_t *skip){
  Expr *e=&expr_nodes[root];
  if(e->kind!=N_LT)return 0;
  Expr *a=&expr_nodes[e->lhs], *b=&expr_nodes[e->rhs];
  if(a->kind!=N_VAR||b->kind!=N_VAR)return 0;
  int l=home_reg(a->var),r=home_reg(b->var);
  if(l<0||r<0)return 0;
  EM(0x45,0x39,(uint8_t)(0xc0|(r<<3)|l)); /* cmp rLeft,rRight */
  *skip=emit_jump(0x83); /* jae out */
  return 1;
}
static void emit_print(void) {
  if(!allow_stdout)fail("print requires supervisor capability 'stdout'");
  /* eax = value; preserve value across allocating a temporary scratch area */
  EM(0x48,0x83,0xec,0x30); /* sub rsp,48 */
  EM(0x48,0x8d,0x74,0x24,0x20); /* lea rsi,[rsp+32] */
  EM(0xc6,0x06,0x0a); /* mov byte [rsi],10 newline */
  EM(0xb9,0x01,0x00,0x00,0x00); /* mov ecx,1 length */
  EM(0xbb,0x0a,0x00,0x00,0x00); /* mov ebx,10 divisor */
  size_t loop=clen;
  EM(0x31,0xd2); /* xor edx,edx */
  EM(0xf7,0xf3); /* div ebx unsigned eax / 10 */
  EM(0x80,0xc2,0x30); /* add dl,'0' */
  EM(0x48,0xff,0xce); /* dec rsi */
  EM(0x88,0x16); /* mov [rsi],dl */
  EM(0x48,0xff,0xc1); /* inc rcx */
  EM(0x85,0xc0); /* test eax,eax */
  patch(emit_jump(0x85),loop); /* jnz loop */
  EM(0x89,0xca); /* mov edx,ecx length */
  EM(0xbf,0x01,0x00,0x00,0x00); /* stdout fd */
  EM(0xb8,0x01,0x00,0x00,0x00); /* write syscall */
  EM(0x0f,0x05); /* syscall */
  EM(0x48,0x83,0xc4,0x30); /* add rsp,48 */
}
/* Exact f64 output for differential verification: print_bits emits the
 * IEEE-754 binary64 payload as 0x + 16 hexadecimal digits + newline.
 * This is intentionally NOT a decimal floating-point formatter. */
static void emit_print_bits(void){
  if(!allow_stdout)fail("print_bits requires supervisor capability 'stdout'");
  EM(0x66,0x48,0x0f,0x7e,0xc0); /* movq rax,xmm0 */
  EM(0x49,0x89,0xc0); /* mov r8,rax */
  EM(0x48,0x83,0xec,0x20); /* 32-byte scratch */
  EM(0xc6,0x04,0x24,0x30); /* '0' */
  EM(0xc6,0x44,0x24,0x01,0x78); /* 'x' */
  /* Generate a compact runtime nibble loop instead of sixteen copies of
   * the digit converter. ROL makes the next high nibble available in AL;
   * all 64 payload bits, including NaN payloads and negative zero, survive. */
  EM(0xb9,0x10,0x00,0x00,0x00); /* mov ecx,16 */
  EM(0x48,0x8d,0x7c,0x24,0x02); /* lea rdi,[rsp+2] */
  size_t hex_loop=clen;
  EM(0x49,0xc1,0xc0,0x04); /* rol r8,4 */
  EM(0x4c,0x89,0xc0); /* mov rax,r8 */
  EM(0x83,0xe0,0x0f); /* and eax,15 */
  EM(0x3c,0x0a); /* cmp al,10 */
  size_t digit=emit_jump(0x82); /* jb decimal digit */
  EM(0x04,0x57); /* add al,87 */
  size_t done=emit_jmp();
  patch(digit,clen);
  EM(0x04,0x30); /* add al,48 */
  patch(done,clen);
  EM(0x88,0x07); /* mov [rdi],al */
  EM(0x48,0xff,0xc7); /* inc rdi */
  EM(0xff,0xc9); /* dec ecx */
  patch(emit_jump(0x85),hex_loop); /* jnz hex_loop */
  EM(0xc6,0x44,0x24,0x12,0x0a); /* newline */
  EM(0xb8,0x01,0x00,0x00,0x00); /* SYS_write */
  EM(0xbf,0x01,0x00,0x00,0x00); /* stdout */
  EM(0x48,0x89,0xe6); /* mov rsi,rsp */
  EM(0xba,0x13,0x00,0x00,0x00); /* 19 bytes */
  EM(0x0f,0x05); /* syscall */
  EM(0x48,0x83,0xc4,0x20); /* release scratch */
}
static void statements(int block);
static void statement(void){
  last_statement_was_increment=0;
  if(take("let")){
    char name[128];identifier(name);expect(":");
    if(take("[")){
      ValueType element=TYPE_U32;
      if(take("u32"))element=TYPE_U32;
      else if(take("f64"))element=TYPE_F64;
      else fail("array element type must be u32 or f64");
      expect(";");
      uint32_t dims[MAX_DIMS]={0};int ndim=0;
      for(;;){
        if(tok.kind!=TK_NUMBER)fail("array dimension must be a u32 integer literal");
        if(ndim==MAX_DIMS)fail("array rank must be 1..3");
        dims[ndim++]=tok.num;next();
        if(!take(";"))break;
      }
      expect("]");expect(";");
      int v=declare_array(name,dims,ndim,element);
      emit_array_zero(v);
      return;
    }
    ValueType type=TYPE_U32;
    if(take("u32"))type=TYPE_U32;
    else if(take("f64"))type=TYPE_F64;
    else fail("expected u32 or f64 type");
    expect("=");
    /* Defer declaration to reject references before initialization. */
    int root=expression_tree();expect(";");
    if(expr_nodes[root].type!=type)fail("initializer type does not match declaration");
    if(type==TYPE_F64)emit_f64_expr(root);else emit_expr(root);
    int v=declare_var(name);vars[v].type=type;
    if(type==TYPE_F64)store_f64(v);else store_var(v);
    return;
  }
  if(take("while")){
    size_t loop=clen;
    int root=expression_tree();expect("{");
    if(expr_nodes[root].type!=TYPE_U32)fail("while condition must be u32");
    /* Candidate for semantics-preserving, register-resident unrolling:
     *   while i < limit { ...; i = i + 1; }
     * The loop must be straight-line (no nested loops, I/O, or arg parsing),
     * must increment i exactly once and never modify limit.
     * The loop guard is unsigned and strict; no wrap can occur in a completed
     * iteration because i + 1 <= limit <= UINT32_MAX.
     */
    int iv=-1,bv=-1;
    Expr *cond=&expr_nodes[root];
    if(cond->kind==N_LT){
      Expr *lhs=&expr_nodes[cond->lhs], *rhs=&expr_nodes[cond->rhs];
      if(lhs->kind==N_VAR && rhs->kind==N_VAR &&
         lhs->var!=rhs->var && home_reg(lhs->var)>=0 && home_reg(rhs->var)>=0){
        iv=lhs->var; bv=rhs->var;
      }
    }
    size_t skip=0;
    if(!emit_fast_condition(root,&skip)){
      emit_expr(root);
      EM(0x85,0xc0); /* test eax,eax */
      skip=emit_jump(0x84); /* jz after loop */
    }
    size_t body_start=clen;
    int jumps_before=jump_count;
    int iw_before=iv>=0 ? writes[iv] : -1;
    int bw_before=bv>=0 ? writes[bv] : -1;
    int ir_before=iv>=0 ? reads[iv] : -1;
    statements(1);
    size_t body_end=clen;
    int eligible=iv>=0 && bv>=0 && jump_count==jumps_before &&
      writes[iv]==iw_before+1 && writes[bv]==bw_before &&
      last_assigned==iv && last_increment==1 &&
      body_end>body_start && body_end-body_start<4096;
    /* If the induction variable is not otherwise read inside the body, its
     * updates can be combined into a single add per unrolled group. */
    int can_combine_increment=eligible && last_statement_was_increment &&
      reads[iv]==ir_before && body_end-body_start>=3 &&
      code[body_end-3]==0x41 && code[body_end-2]==0xff &&
      code[body_end-1]==(uint8_t)(0xc0|home_reg(iv));
    if(eligible && can_combine_increment){
      /* General induction-variable elimination for a straight-line loop.
       * Let trip count = limit - i, provided i < limit initially. Because
       * i is not read in the body and advances by exactly one per iteration,
       * the loop can use a private countdown in ebx and set i=limit once.
       * This preserves the source-visible final value even if i is printed
       * or used by later statements. No algorithm-specific pattern matching.
       */
      size_t body_len=body_end-body_start;
      uint8_t *body=malloc(body_len);
      if(!body){perror("malloc");exit(1);}
      memcpy(body,code+body_start,body_len);
      clen=loop;
      EM(0x45,0x39,(uint8_t)(0xc0|(home_reg(bv)<<3)|home_reg(iv)));
      size_t no_iterations=emit_jump(0x83); /* jae done */
      load_var(bv);
      EM(0x89,0xc3); /* mov ebx,eax */
      load_var(iv);
      EM(0x29,0xc3); /* sub ebx,eax; i < limit so result != 0 */
      size_t countdown_loop=clen;
      emitbytes(body,body_len-3); /* omit original final inc i */
      EM(0xff,0xcb); /* dec ebx */
      patch(emit_jump(0x85),countdown_loop); /* jnz loop */
      load_var(bv);store_var(iv); /* source-visible i = limit after loop */
      patch(no_iterations,clen);
      free(body);
    } else {
      patch(emit_jmp(),loop);
      patch(skip,clen);
    }
    last_assigned=-1;last_increment=0;
    return;
  }
  if(take("print_bits")){
    int root=expression_tree();expect(";");
    if(expr_nodes[root].type!=TYPE_F64)fail("print_bits requires f64");
    emit_f64_expr(root);emit_print_bits();return;
  }
  if(take("print")){
    int root=expression_tree();expect(";");
    if(expr_nodes[root].type!=TYPE_U32)fail("print currently supports u32 only");
    emit_expr(root);emit_print();return;
  }
  if(tok.kind==TK_IDENT){
    int v=lookup(tok.text);
    if(v<0)fail("assignment to undeclared variable");
    next();
    if(take("[")){
      if(!vars[v].is_array)fail("cannot index scalar variable");
      expr_count=0;
      IndexRef ref=parse_index_ref(v);expect("=");
      int value=parse_expr(0);expect(";");
      if(expr_nodes[value].type!=vars[v].type)
        fail("array element assignment type mismatch");
      emit_index_offset(v,ref.indices,ref.ndim);
      emit1(0x50); /* save checked linear index while evaluating RHS */
      if(vars[v].type==TYPE_F64)emit_f64_expr(value);
      else emit_expr(value);
      emit1(0x59); /* pop rcx=index */
      if(vars[v].type==TYPE_F64){
        EM(0xf2,0x0f,0x11,0x84,0xcd);emit4((uint32_t)-vars[v].offset);
        /* movsd [rbp+rcx*8-offset],xmm0 */
      }else{
        EM(0x89,0x84,0x8d);emit4((uint32_t)-vars[v].offset);
        /* mov [rbp+rcx*4-offset],eax */
      }
      last_assigned=-1;last_increment=0;
      return;
    }
    if(vars[v].is_array)fail("array assignment requires an index");
    expect("=");int root=expression_tree();expect(";");
    if(expr_nodes[root].type!=vars[v].type)fail("assignment type mismatch");
    if(vars[v].type==TYPE_F64){
      emit_f64_expr(root);store_f64(v);writes[v]++;
      last_assigned=-1;last_increment=0;
      return;
    }
    /* Record source-level writes, not machine-code bytes, so the optimizer
     * does not confuse optimizations with proof of loop induction. */
    Expr *e=&expr_nodes[root];
    last_increment=e->kind==N_ADD && expr_nodes[e->lhs].kind==N_VAR &&
      expr_nodes[e->lhs].var==v && expr_nodes[e->rhs].kind==N_IMM &&
      expr_nodes[e->rhs].imm==1;
    last_assigned=v;writes[v]++;
    last_statement_was_increment=last_increment;
    if(!emit_fast_assignment(v,root)){emit_expr(root);store_var(v);}
    return;
  }
  fail("expected let, while, print, or assignment");
}
static void statements(int block){
  while(tok.kind!=TK_EOF && !(block&&is("}"))) statement();
  if(block)expect("}");
}
static ValueType parse_type(void){
  if(take("u32"))return TYPE_U32;
  if(take("f64"))return TYPE_F64;
  fail("expected u32 or f64 type");return TYPE_U32;
}
/* Function-local loop control: each nesting level owns its exit patches. */
#define MAX_FN_LOOP_DEPTH 32
#define MAX_FN_BREAKS 1024
static struct { size_t head; size_t breaks[MAX_FN_BREAKS]; int nbreaks; } fn_loop_stack[MAX_FN_LOOP_DEPTH];
static int fn_loop_depth=0;
static void fn_local_statements(int nested);
static void fn_if_statement(void){
  int guard=expression_tree();
  if(expr_nodes[guard].type!=TYPE_U32)fail("function if guard must be u32");
  expect("{");emit_expr(guard);EM(0x85,0xc0);
  size_t else_jump=emit_jump(0x84);
  fn_local_statements(1);expect("}");
  if(take("else")){
    size_t end_jump=emit_jmp();patch(else_jump,clen);
    if(take("if"))fn_if_statement();
    else {expect("{");fn_local_statements(1);expect("}");}
    patch(end_jump,clen);
  }else patch(else_jump,clen);
}
static void fn_local_statements(int nested){
  int scope_start=fn_local_count;
  while(tok.kind!=TK_EOF && !(nested && is("}")) && (nested || !is("return"))){
    if(nested && take("return")){
      int result=expression_tree();expect(";");
      if(expr_nodes[result].type!=functions[active_function].result_type)
        fail("function early return type mismatch");
      if(functions[active_function].result_type==TYPE_U32)emit_expr(result);
      else emit_f64_expr(result);
      EM(0xc9,0xc3); /* leave; ret: restore this function frame */
      continue;
    }
    if(take("let")){
      /* A function-local declaration may now occur in a nested control-flow
       * block.  Slots are unique for the whole function, so branches and
       * loop back-edges never alias an existing variable's stack home. */
      if(fn_local_count==MAX_FN_LOCALS)fail("too many function locals");
      char name[128];identifier(name);
      for(int i=0;i<functions[active_function].arity;i++)
        if(!strcmp(name,parameter_name[i]))fail("local shadows parameter");
      for(int i=0;i<fn_local_count;i++)
        if(!strcmp(name,fn_locals[i].name))fail("duplicate function local");
      expect(":");ValueType type=parse_type();expect("=");
      int init=expression_tree();expect(";");
      if(expr_nodes[init].type!=type)fail("function local initializer type mismatch");
      if(type==TYPE_F64){emit_f64_expr(init);EM(0xf2,0x0f,0x11,0x85);}
      else {emit_expr(init);EM(0x89,0x85);}
      emit4((uint32_t)(-24-8*fn_local_count));
      strcpy(fn_locals[fn_local_count].name,name);
      fn_locals[fn_local_count].type=type;fn_local_count++;
      continue;
    }
    if(take("while")){
      if(fn_loop_depth==MAX_FN_LOOP_DEPTH)fail("function loop nesting limit exceeded");
      size_t loop=clen;
      fn_loop_stack[fn_loop_depth].head=loop;
      fn_loop_stack[fn_loop_depth].nbreaks=0;
      fn_loop_depth++;
      int guard=expression_tree();
      if(expr_nodes[guard].type!=TYPE_U32)fail("function while guard must be u32");
      expect("{");
      emit_expr(guard);
      EM(0x85,0xc0); /* test eax,eax */
      size_t done=emit_jump(0x84); /* jz done */
      fn_local_statements(1);
      expect("}");
      patch(emit_jmp(),loop);
      patch(done,clen);
      fn_loop_depth--;
      for(int bi=0;bi<fn_loop_stack[fn_loop_depth].nbreaks;bi++)
        patch(fn_loop_stack[fn_loop_depth].breaks[bi],clen);
      continue;
    }
    if(take("break")){
      if(!fn_loop_depth)fail("break outside function-local loop");
      expect(";");
      int level=fn_loop_depth-1;
      if(fn_loop_stack[level].nbreaks==MAX_FN_BREAKS)fail("too many break statements");
      fn_loop_stack[level].breaks[fn_loop_stack[level].nbreaks++]=emit_jmp();
      continue;
    }
    if(take("continue")){
      if(!fn_loop_depth)fail("continue outside function-local loop");
      expect(";");patch(emit_jmp(),fn_loop_stack[fn_loop_depth-1].head);
      continue;
    }
    if(take("{")){ /* explicit lexical block inside a native function */
      fn_local_statements(1);expect("}");continue;
    }
    if(take("if")){fn_if_statement();continue;}
    if(take("print_bits")){
      int root=expression_tree();expect(";");
      if(expr_nodes[root].type!=TYPE_F64)fail("print_bits requires f64");
      emit_f64_expr(root);emit_print_bits();continue;
    }
    if(take("print")){
      int root=expression_tree();expect(";");
      if(expr_nodes[root].type!=TYPE_U32)fail("print requires u32");
      emit_expr(root);
      /* emit_print uses RBX for division. Preserve the callee-saved register
       * when invoked from a System V AMD64 function. */
      EM(0x53); /* push rbx */
      emit_print();
      EM(0x5b); /* pop rbx */
      continue;
    }
    if(tok.kind!=TK_IDENT)fail("expected function-local assignment or while");
    char name[128];identifier(name);
    int li=-1;
    for(int i=0;i<fn_local_count;i++)if(!strcmp(name,fn_locals[i].name))li=i;
    if(li<0 && take("[")){
      Function *f=&functions[active_function];
      int pi=-1;
      for(int i=0;i<f->arity;i++)if(!strcmp(name,parameter_name[i]) && f->param_type[i]==TYPE_PTR)pi=i;
      if(pi<0)fail("indexed assignment target must be an array parameter");
      expr_count=0;IndexRef ref=parse_param_indices(pi);expect("=");
      int rhs=parse_expr(0);expect(";");
      if(expr_nodes[rhs].type!=f->element[pi])fail("array parameter assignment type mismatch");
      emit_shape_offset(f->param_dims[pi],ref.indices,ref.ndim);
      emit1(0x50); /* preserve checked index across RHS calls */
      if(f->element[pi]==TYPE_F64)emit_f64_expr(rhs);else emit_expr(rhs);
      emit1(0x59);
      EM(0x48,0x8b,0x55,(uint8_t)(-8-8*pi));
      if(f->element[pi]==TYPE_F64)EM(0xf2,0x0f,0x11,0x04,0xca);
      else EM(0x89,0x04,0x8a);
      continue;
    }
    if(li<0)fail("assignment target must be a function local");
    expect("=");int rhs=expression_tree();expect(";");
    if(expr_nodes[rhs].type!=fn_locals[li].type)fail("function local assignment type mismatch");
    if(fn_locals[li].type==TYPE_F64){emit_f64_expr(rhs);EM(0xf2,0x0f,0x11,0x85);}
    else {emit_expr(rhs);EM(0x89,0x85);}
    emit4((uint32_t)(-24-8*li));
  }
  if(nested)fn_local_count=scope_start; /* nested declarations are block-scoped */
}
static ValueType parse_param_type(int f,int i){
  if(!take("["))return parse_type();
  functions[f].element[i]=parse_type();expect(";");
  uint32_t remaining=MAX_ARRAY_TOTAL*4/(functions[f].element[i]==TYPE_F64?8:4);
  do {
    int rank=functions[f].param_rank[i];
    if(rank>=MAX_DIMS || tok.kind!=TK_NUMBER || !tok.num || tok.num>MAX_ARRAY_LENGTH || tok.num>remaining)fail("invalid array parameter shape");
    remaining/=tok.num;functions[f].param_dims[i][rank]=tok.num;functions[f].param_rank[i]++;next();
  } while(take(";"));
  expect("]");return TYPE_PTR;
}
static void parse_function(void){
  if(function_count>=64)fail("too many functions");
  int f=function_count++;
  identifier(functions[f].name);
  for(int i=0;i<f;i++)if(!strcmp(functions[i].name,functions[f].name))fail("duplicate function");
  expect("(");functions[f].arity=0;parameter_name[0][0]=0;parameter_name[1][0]=0;
  if(!take(")")){identifier(parameter_name[0]);expect(":");
    functions[f].param_type[0]=parse_param_type(f,0);functions[f].arity=1;
    if(take(",")){
      identifier(parameter_name[1]);
      if(!strcmp(parameter_name[0],parameter_name[1]))fail("duplicate parameter name");
      expect(":");functions[f].param_type[1]=parse_param_type(f,1);
      functions[f].arity=2;
    }
    expect(")");}
  expect("-");expect(">");functions[f].result_type=parse_type();expect("{");
  functions[f].entry=clen;active_function=f;fn_local_count=0;fn_loop_depth=0;
  EM(0x55,0x48,0x89,0xe5,0x48,0x81,0xec); /* aligned frame for parameters and locals */
  emit4(FN_FRAME_BYTES);
  int intreg=0, floatreg=0;
  for(int i=0;i<functions[f].arity;i++){
    if(functions[f].param_type[i]!=TYPE_F64){
      if(functions[f].param_type[i]==TYPE_PTR)emit1(0x48);
      if(intreg++==0){if(i==0)EM(0x89,0x7d,0xf8);else EM(0x89,0x7d,0xf0);}
      else EM(0x89,0x75,0xf0); /* second integer: esi */
    }else{
      if(floatreg++==0){if(i==0)EM(0xf2,0x0f,0x11,0x45,0xf8);else EM(0xf2,0x0f,0x11,0x45,0xf0);}
      else EM(0xf2,0x0f,0x11,0x4d,0xf0); /* second float: xmm1 */
    }
  }
  while(take("let")){
    if(fn_local_count==MAX_FN_LOCALS)fail("too many function locals");
    char name[128];identifier(name);
    for(int i=0;i<functions[f].arity;i++)if(!strcmp(name,parameter_name[i]))fail("local shadows parameter");
    for(int i=0;i<fn_local_count;i++)if(!strcmp(name,fn_locals[i].name))fail("duplicate function local");
    expect(":");ValueType type=parse_type();expect("=");
    int init=expression_tree();expect(";");
    if(expr_nodes[init].type!=type)fail("function local initializer type mismatch");
    if(type==TYPE_F64){emit_f64_expr(init);EM(0xf2,0x0f,0x11,0x85);}
    else {emit_expr(init);EM(0x89,0x85);}
    emit4((uint32_t)(-24-8*fn_local_count));
    strcpy(fn_locals[fn_local_count].name,name);fn_locals[fn_local_count].type=type;fn_local_count++;
  }
  /* Function-local control flow: frame-relative locals survive every back edge.
   * Each while guard is re-evaluated; nested loops have independent jumps.
   * Return remains a single mandatory trailing statement. */
  fn_local_statements(0);
  expect("return");int root=expression_tree();expect(";");expect("}");
  if(expr_nodes[root].type!=functions[f].result_type)fail("function return type mismatch");
  if(functions[f].result_type==TYPE_U32)emit_expr(root);else emit_f64_expr(root);
  EM(0xc9,0xc3); /* leave; ret */
  active_function=-1;fn_local_count=0;parameter_name[0][0]=0;parameter_name[1][0]=0;
}
static void compile(void){
  /* start: preserve original stack pointer for runtime arg() access */
  EM(0x49,0x89,0xe4); /* mov r12,rsp */
  EM(0x55); /* push rbp */
  EM(0x48,0x89,0xe5); /* mov rbp,rsp */
  EM(0x48,0x81,0xec);emit4(STACK_BYTES); /* reserve scalar and bounded array slots */
  next();
  if(take("module")){char name[128];identifier(name);expect(";");}
  size_t main_jump=emit_jmp();
  while(take("fn"))parse_function();
  patch(main_jump,clen);
  statements(0);
  /* normal process exit 0 */
  EM(0xb8,0x3c,0x00,0x00,0x00); /* mov eax,60 */
  EM(0x31,0xff); /* xor edi,edi */
  EM(0x0f,0x05); /* syscall */
}
static void set16(uint8_t *p,size_t i,uint16_t n){p[i]=n&255;p[i+1]=n>>8;}
static void set32(uint8_t *p,size_t i,uint32_t n){for(int k=0;k<4;k++)p[i+k]=(n>>(k*8))&255;}
static void set64(uint8_t *p,size_t i,uint64_t n){for(int k=0;k<8;k++)p[i+k]=(n>>(k*8))&255;}
static void write_elf(const char *path){
  size_t total=CODE_OFFSET+clen;
  uint8_t *buf=calloc(total,1);if(!buf){perror("calloc");exit(1);}
  memcpy(buf,"\177ELF",4);buf[4]=2;buf[5]=1;buf[6]=1; /* 64-bit little endian */
  set16(buf,16,2);set16(buf,18,62);set32(buf,20,1); /* exec, x86-64, version1 */
  set64(buf,24,BASE_ADDR+CODE_OFFSET);set64(buf,32,64);
  set16(buf,52,64);set16(buf,54,56);set16(buf,56,1);
  set32(buf,64,1);set32(buf,68,5); /* PT_LOAD R|X */
  set64(buf,72,0);set64(buf,80,BASE_ADDR);set64(buf,88,BASE_ADDR);
  set64(buf,96,total);set64(buf,104,total);set64(buf,112,4096);
  memcpy(buf+CODE_OFFSET,code,clen);
  FILE *f=fopen(path,"wb");if(!f){perror(path);free(buf);exit(1);}
  if(fwrite(buf,1,total,f)!=total){perror("write");fclose(f);free(buf);exit(1);}
  if(fclose(f)!=0){perror("close");free(buf);exit(1);}
  if(chmod(path,0755)!=0){perror("chmod");free(buf);exit(1);}
  free(buf);
  fprintf(stderr,"axiomc: compiled %s -> %s (%zu native instruction bytes; %zu byte ELF)\n",in_path,path,clen,total);
}
static char*read_file(const char *path){
  FILE *f=fopen(path,"rb");if(!f){perror(path);exit(1);}
  if(fseek(f,0,SEEK_END)!=0){perror("seek");exit(1);}
  long size=ftell(f);if(size<0||size>4*1024*1024){fprintf(stderr,"axiomc: source too large\n");exit(1);}
  rewind(f);char *p=malloc((size_t)size+1);if(!p){perror("malloc");exit(1);}
  if(fread(p,1,(size_t)size,f)!=(size_t)size){perror("read");exit(1);}
  fclose(f);p[size]=0;return p;
}
static void read_policy(const char *path){
  FILE *f=fopen(path,"r");if(!f){perror(path);exit(1);}
  char str[256];
  while(fgets(str,sizeof(str),f)){
    char *p=str;while(isspace((unsigned char)*p))p++;
    if(*p=='#'||*p==0)continue;
    size_t n=strlen(p);while(n&&isspace((unsigned char)p[n-1]))p[--n]=0;
    if(strcmp(p,"allow stdout")==0)allow_stdout=1;
    else if(strcmp(p,"allow argv")==0)allow_argv=1;
    else{fprintf(stderr,"axiomc: unknown policy rule '%s'\n",p);exit(1);}
  }
  if(ferror(f)){perror("policy read");exit(1);}fclose(f);
}
int main(int argc,char**argv){
  const char *policy=NULL,*out=NULL;
  if(argc==5 && strcmp(argv[1],"--policy")==0){policy=argv[2];in_path=argv[3];out=argv[4];}
  else if(argc==3){in_path=argv[1];out=argv[2];}
  else {fprintf(stderr,"Usage: %s [--policy supervisor.policy] source.ax executable\n",argv[0]);return 2;}
  if(policy)read_policy(policy);
  source=read_file(in_path);
  compile();
  write_elf(out);
  free((void*)source);
  return 0;
}
