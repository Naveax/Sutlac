using System;
using System.Buffers.Binary;
using System.IO;
internal static class Program {
    static int Main(string[] args) {
        Span<byte> b = stackalloc byte[8];
        Console.OpenStandardInput().ReadExactly(b);
        ulong n=BinaryPrimitives.ReadUInt64LittleEndian(b),x=1,t=0;
        unchecked {
            if(args[0]=="branch"){
                for(ulong i=0;i<n;i++){x=x*2862933555777941757UL+3037000493UL;if(x<9223372036854775808UL)t+=x;else t^=x;}
            }else{for(ulong i=0;i<n;i++)x=(x^i)*6364136223846793005UL+1;t=x;}
        }
        BinaryPrimitives.WriteUInt64LittleEndian(b,t);
        Console.OpenStandardOutput().Write(b);return 0;
    }
}
