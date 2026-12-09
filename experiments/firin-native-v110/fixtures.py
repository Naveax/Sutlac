import pathlib
R=pathlib.Path(__file__).resolve().parent
NAMES=('array','array_state','register','constant_call','constant','empty','invariant','repeated','scheduled','super45','super81','dep0','dep1','dep2','dep4','dep8','scheduled_zero','scheduled_one','scheduled_negative','scheduled_pow2','scheduled_negpow2','lea7','lea11','lea13','lea17','lea19','lea21','lea37','lea41','lea73','chain3','chain6','chain12','reuse2','reuse4','reuse8','dep6','dep10','dep12','dep16','dep24','dep256','dep65536','dep4294967296','dep9223372036854775808','dep18446744073709551614','odd0','odd1','odd2','odd3','odd4','odd5','hash0','hash1','hash2','hash3','hash4','hash5','hash6','hash7','hash8','large22','largegold','largeneg','parallel14','parallel22','parallel23','parallel26','parallel29','parallel33','parallel38','parallel39','parallel42','parallel43','parallel49','parallel74','parallel75','parallel77','cell_add','cell_sub','cell_xor','cell_mul','simd_add_127','simd_xor_127','simd_add_512','simd_xor_512','simd_add_2048','simd_xor_2048','simd_add_4096','simd_xor_4096','ssa_dag_1','ssa_dag_8','ssa_dag_32','ssa_dag_128','ssa_seq_1','ssa_seq_8','ssa_seq_32','ssa_seq_128','ssa_mem_1','ssa_mem_8','ssa_mem_32','ssa_mem_128','mod_const_3','mod_const_5','mod_const_6','mod_const_7','mod_const_9','mod_const_10','mod_const_257','mod_const_65537','mod_runtime_one','mod_runtime_mask','mod_runtime_small','mod_runtime_wide','affine_sum','affine_cancel','affine_bias','affine_multi','identity_factor','identity_square','identity_cross','identity_mutation','fib_compact','coupled_compact','dual_same','dual_different','dual_adjacent','cfg_loop','cfg_backedge','ipa_projection')
ODD=[["1","0"],["3","0"],["7","0"],["45","0"],["81","0"],["45","9223372036854775808"]]
HASH=[["1099511628211","13"],["1099511628211","0"],["1099511628211","9223372036854775808"],["45","13"],["45","0"],["1","13"],["6","13"],["24","13"],["0","13"]]
CELL={'add':'+','sub':'-','xor':'^','mul':'*'}
EXTRA={
    'fib_compact': ("let n=input64\nlet a=input64\nlet b=input64\nlet c=0\nlet i=0\nwhile i<n\nset c=a\nset a=a+b\nset b=c\nset i=i+1\nend\nwrite64 a\nexit 0\n",2),
    'coupled_compact': ("let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nwhile i<n\nset a=a*3+b+7\nset b=b*5+a\nset i=i+1\nend\nwrite64 a\nexit 0\n",2),
    'mod_const_3': ("let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%3\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'mod_const_5': ("let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%5\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'mod_const_6': ("let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%6\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'mod_const_7': ("let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%7\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'mod_const_9': ("let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%9\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'mod_const_10': ("let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%10\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'mod_const_257': ("let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%257\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'mod_const_65537': ("let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%65537\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'mod_runtime_one': ("let n=input64\nlet a=input64\nlet m=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%m\nset i=i+1\nend\nwrite64 t\nexit 0\n",2),
    'mod_runtime_mask': ("let n=input64\nlet a=input64\nlet m=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%m\nset i=i+1\nend\nwrite64 t\nexit 0\n",2),
    'mod_runtime_small': ("let n=input64\nlet a=input64\nlet m=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%m\nset i=i+1\nend\nwrite64 t\nexit 0\n",2),
    'mod_runtime_wide': ("let n=input64\nlet a=input64\nlet m=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%m\nset i=i+1\nend\nwrite64 t\nexit 0\n",2),
    'affine_sum': ("let n=input64\nlet a=input64\nlet i=0\nlet t=a\nwhile i<n\nset t=t*7+t*3\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'affine_cancel': ("let n=input64\nlet a=input64\nlet i=0\nlet t=a\nwhile i<n\nset t=t*4-t*4\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'affine_bias': ("let n=input64\nlet a=input64\nlet i=0\nlet t=a\nwhile i<n\nset t=(t*7+t*3+5)*3-17\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'affine_multi': ("let n=input64\nlet a=input64\nlet i=0\nlet t=a\nwhile i<n\nset t=(t*7+a*3)-(a*3+t*2)\nset i=i+1\nend\nwrite64 t\nexit 0\n",1),
    'identity_factor': ("let n=input64\nlet a=input64\nlet b=input64\nlet t=0\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nwrite64 t\nexit 0\n",2),
    'identity_square': ("let n=input64\nlet a=input64\nlet b=input64\nlet t=0\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nset t=t+(n*n-a*a)\nset n=n+1\nwrite64 t\nexit 0\n",2),
    'identity_cross': ("let n=input64\nlet a=input64\nlet b=input64\nlet t=0\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nset t=t+((n+a)*(n+a)-(n-a)*(n-a))\nset n=n+1\nwrite64 t\nexit 0\n",2),
    'identity_mutation': ("let n=input64\nlet a=input64\nlet b=input64\nlet t=0\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nset t=t+(n*a+n*b)\nset n=n+1\nwrite64 t\nexit 0\n",2),
}
def custom(kind):
    if kind in ('dual_same','dual_different','dual_adjacent'):
        same=kind!='dual_different';adj=kind=='dual_adjacent';other='a' if same else 'b'
        s='array a[2048]\n'+('' if same else 'array b[2048]\n')+'let n=input64\nlet x=input64\nlet y=input64\nlet i=0\nlet t=7\nlet u=11\n'
        s+='while i<2048\nset a[i]=((i*i)^x)+y\n'
        if not same:s+='set b[i]=((i*i)^y)+x\n'
        s+='set i=i+1\nend\nset i=0\nwhile i<n\nset t=t+a[i]\n'
        if adj:s+='set i=i+1\nend\nset i=0\nwhile i<n\n'
        s+=f'set u=u^{other}[i]\nset i=i+1\nend\nset t=t^u\nwrite64 t\nexit 0\n'
        return s,3
    if kind in ('cfg_loop','cfg_join','cfg_backedge','cfg_trap'):
        s='let n=input64\nlet a=input64\nlet i=0\nlet b=3\nlet t=7\n'
        for _ in range(8):
            if kind=='cfg_join':s+='if a<10\nset b=3\nelse\nset b=3\nend\nif b==3\nset t=t+a\nelse\nset t=t*19\nend\n'
            else:
                s+='set i=0\nwhile i<n\nif b==3\nset t=t+a\nelse\nset t=t%0\nend\n' if kind=='cfg_trap' else 'set i=0\nwhile i<n\nif b==3\nset t=t+a\nelse\nset t=t*19\nend\n'
                if kind=='cfg_backedge':s+='set b=4\n'
                s+='set i=i+1\nend\n'
        return s+'write64 t\nexit 0\n',2
    if kind in ('ipa_projection','ipa_constant','ipa_trap'):
        fn={'ipa_projection':'let c=a*b\nreturn (a+b)-b\n','ipa_constant':'let c=a*b\nreturn 9\n','ipa_trap':'let c=a%b\nreturn a\n'}[kind]
        s='fn f(a,b)\n'+fn+'end\nlet a=input64\nlet b=input64\nlet t=0\n'
        for _ in range(64):s+='set t=f(a+1,b)\nset a=a+t\n'
        return s+'write64 t\nexit 0\n',2
    raise ValueError(kind)

V100_EXTRA=["dual_same","dual_different","dual_adjacent","cfg_loop","cfg_backedge","ipa_projection"]
for _case in V100_EXTRA:
    _src,_argc=custom(_case)
    EXTRA[_case]=(_src,_argc-1)
def fixture(case):
    if case in EXTRA:return EXTRA[case][0]
    if case.startswith('parallel'):
        m=case[8:]
        return 'let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+m+'\nset t=t+i\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    if case.startswith('cell_'):
        op=CELL[case[5:]]
        return 'array arr[16]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=0\nlet t=7\nset arr[k]=v\nwhile i<n\nset t=t'+op+'arr[k]\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    if case.startswith('simd_'):
        _,kind,length=case.split('_');op=CELL[kind]
        return f'array arr[{length}]\nlet n=input64\nlet x=input64\nlet y=input64\nlet i=0\nlet j=0\nlet t=7\nwhile j<{length}\nset arr[j]=j*x+y\nset j=j+1\nend\nwhile i<n\nset t=t{op}arr[i]\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    if case.startswith('ssa_'):
        _,kind,count=case.split('_');count=int(count)
        source='let n=input64\n'+''.join(f'let {x}=input64\n' for x in 'abcdefg')+'let t=n\n'
        if kind=='dag':body='set t=t^(((a*b)+(c*d))^((e*f)+(g*n)))\n'
        elif kind=='seq':body='set t=((t+a)^b)*c-d+e\nset t=t^f\nset t=t+g\n'
        else:
            source='array x[16]\narray y[16]\n'+source+'set x[a]=c\nset y[b]=d\n'
            body='set t=(t+x[a])^x[a]\nset y[b]=e\nset t=t+y[b]\nset x[b]=f\nset t=t^x[a]\n'
        return source+body*count+'write64 t\nexit 0\n'
    if case.startswith('odd'):
        m,k=ODD[int(case[3:])]
        return 'let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+m+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    if case.startswith('hash'):
        m,k=HASH[int(case[4:])]
        return 'array a[16]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=0\nlet t=7\nset a[k]=v\nwhile i<n\nset t=(t^a[k])*'+m+'\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    if case.startswith('large'):return fixture('scheduled')
    if case=='empty':return ('let n=input64\nwrite64 n\nexit 0\n')
    elif case=='register':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case in ('super45','super81'):return ('let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+case[5:]+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case.startswith('dep') or case.startswith('lea'):
        return 'let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+case[3:]+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    elif case.startswith('chain'):
        expr='t';terms=[('+','a'),('^','b'),('*','c'),('-','d'),('+','e'),('^','f')]
        for j in range(int(case[5:])):
            op,rhs=terms[j%6];expr=f'({expr}{op}{rhs})'
        return 'let n=input64\nlet i=0\nlet t=input64\n'+''.join(f'let {x}=input64\n' for x in 'abcdef')+'while i<n\nset t='+expr+'\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    elif case.startswith('reuse'):
        expr='t'
        for j in range(int(case[5:])):expr=f'({expr}{"+^*-"[j%4]}a[k])'
        return 'array a[4096]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=0\nlet t=7\nset a[k]=v\nwhile i<n\nset t='+expr+'\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    elif case.startswith('scheduled'):return ('let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=0\nlet t=0\nlet s=0\nwhile i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\nwrite64 s\nexit 0\n')
    elif case=='repeated':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(a*b)+((a*b)^t)\nset a=a+1\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='invariant':return ('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^(a*b))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='constant':return ('let n=input64\nlet a=13\nlet b=19\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^((a*b+17)*(a+b+11)))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    elif case=='constant_call':return ('fn f(a,b)\nreturn (a*7+b)%997\nend\nfn g(a,b)\nreturn f(a,b)*3+5\nend\nlet n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^g(123,456))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
    else:return ((R.parent/'firin-native-v16'/(case+'.stc')).read_text())

def argc(case):
    if case in EXTRA:return EXTRA[case][1]
    if case.startswith('parallel'):return 1
    if case.startswith(('cell_','simd_')):return 2
    if case.startswith('ssa_'):return 7
    if case.startswith('odd'):return 1
    if case.startswith('hash'):return 2
    if case.startswith('large'):return 4
    return 7 if case.startswith('chain') else 4 if case.startswith('scheduled') else 2 if case in ('register','invariant','repeated') or case.startswith('reuse') else 1 if case in ('super45','super81') or case.startswith(('dep','lea')) else 0
STRIDES={"scheduled_zero":0,"scheduled_one":1,"scheduled_negative":-1,"scheduled_pow2":256,"scheduled_negpow2":-256}
def words_for(case,n,rng):
    v=[n]+[rng.getrandbits(64) for _ in range(argc(case))]
    if case=='mod_runtime_one':v[2]=1
    if case=='mod_runtime_mask':v[2]=1<<((v[2]%63)+1)
    if case=='mod_runtime_small':v[2]=3+2*(v[2]%127)
    if case=='mod_runtime_wide':v[2]|=1<<63
    if case.startswith('cell_'):v[1]%=16
    if case.startswith('ssa_mem_'):v[1]%=16;v[2]%=16
    if case.startswith('odd'):v[1]=int(ODD[int(case[3:])][1])
    if case.startswith('hash'):v[1]=7;v[2]=int(HASH[int(case[4:])][1])
    if case.startswith('large'):v[4]=({'large22':22,'largegold':0x9e3779b97f4a7c15,'largeneg':-3}[case]-v[2])%2**64
    if case in STRIDES:v[4]=(STRIDES[case]-v[2])%2**64
    if case.startswith('reuse'):v[1]%=4096
    return v

def sizes(case):
    if case.startswith('dual_'):return (17,256,1200),(19,512,1600),(0,1,7,127,1023,2048)
    if case.startswith('cfg_') or case=='ipa_projection':return (17,256,1200),(19,512,1600),(0,1,7,127,1024,32749)
    if case in ('fib_compact','coupled_compact'):return (257,4096,12000),(17,7001,16000),(0,1,2,7,127,1048576)
    # SSA cases have fixed static repetition counts; n is an input seed,
    # not a size. The three final inputs still remain independent.
    if case.startswith('simd_'):
        k=int(case.rsplit('_',1)[1])
        return (1,k//3,k-1),(2,k//5,k//2),(0,3,4,7,k*3//4,k)
    return (257,4096,12000),(17,7001,16000),((0,1,2,1048576,4194304,16777216) if case.startswith('large') else (0,1,2,127,20000,32749))
