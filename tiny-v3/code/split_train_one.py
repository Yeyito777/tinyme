"""Run the unaltered split study up to one newly trained arm at a time."""
import os,sys,split_study
from pathlib import Path
class Pause(Exception):pass
if __name__=='__main__':
    os.umask(0o077)
    counter=0
    original=split_study.learn.run
    def one(args):
        global counter
        if counter:raise Pause()
        original(args)
        counter+=1
    split_study.learn.run=one
    try:split_study.main(int(sys.argv[1]))
    except Pause:print('done with one complete arm, resume with the same arguments')
