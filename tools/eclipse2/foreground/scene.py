# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import sys
src=Path(sys.argv[1]).read_text()
assert 'float ax=bare?' in src
src=src.replace('if(fwrite(rgba', '''if (argc>4) {
            static unsigned char coverage[H][W];
            for(int y=273;y<H;y++) for(int x=261;x<715;x++)
                coverage[y][x]=hero.sample(x+.5f-ax,y+.5f-ay)[3];
            FILE *f=fopen(argv[4],tick?"ab":"wb");
            if (!f || fwrite(coverage,1,sizeof coverage,f)!=sizeof coverage) return 2;
            fclose(f);
        }
        if(fwrite(rgba''')
Path("scene.cpp").write_text(src)
