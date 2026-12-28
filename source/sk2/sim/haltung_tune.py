import sys
from multiprocessing import Pool
import haltung
if __name__=='__main__':
    J=eval(sys.argv[1])
    with Pool(5) as p:
        for e in p.imap(haltung.kipptest,J): print(e,flush=True)
