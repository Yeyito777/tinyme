"""Optional terminal-only blind comparison of the preselected first training seed."""
import argparse,secrets
from respond import *
def start():
    cli=argparse.ArgumentParser(description='Offline research comparison. No files, scores or chat history are written.')
    cli.add_argument('--greedy',action='store_true',help='take the highest probability token')
    cli.add_argument('--named',action='store_true',help='show the identity of each answer from the start')
    cli.add_argument('--seed',type=int,help='fix the random draws used for generation')
    cli.add_argument('--demo',action='store_true',help='run the reconstructed confirmation once and exit')
    args=cli.parse_args()
    names=['v2','m1o','m1j']
    titles={'v2':'live v2 weights','m1o':'ordinary training','m1j':'JEPA'}
    plan=json.loads((P/'notes/plan.json').read_text())
    assert names==[plan['names'][key][0] for key in ['v2','ordinary','primary']]
    models={}
    for tag in names:
        if tag!='v2':
            record=json.loads((P/'results'/(tag+'.json')).read_text())
            assert checksum(P/'models'/(tag+'.safetensors'))==record['sha']
            assert checksum(V2)==record['initial']
        models[tag]=getmodel(tag)
    if not args.named:secrets.SystemRandom().shuffle(names)
    show=args.named
    seed=secrets.randbits(53) if args.seed is None else int(args.seed)
    history={k:[] for k in names}
    letters={k:chr(65+i) for i,k in enumerate(names)}
    step=0
    def title(k):
        return (letters[k]+'  '+titles[k]) if show else letters[k]
    def reveal():
        for k in names:print(' ',letters[k],' ',titles[k])
    def turn(msg):
        nonlocal step
        step+=1
        for k in names:
            context=history[k]+[msg]
            t=respond(models[k],[dict(context=context)],0 if args.greedy else .67,seed=seed+step)[0]
            t=t or '…'
            history[k]=(context+[t])[-16:]
            print(' ',title(k),' ',t.replace('\n','\n      '),flush=True)
    if args.demo:
        for k in names:history[k]=['can you write me a haiku?', 'oh really']
        turn('yes really try')
        if not show:reveal()
        return
    print('Three local models. Each remembers its own replies. Nothing is sent to Discord.')
    print('/reveal shows names. /same TEXT replaces all three last answers. /reset clears chat. /quit exits.')
    try:
        while True:
            msg=input('\nyou   ').strip()
            if not msg:continue
            if msg in ('/quit','/exit'):break
            if msg=='/reset':
                for k in names:history[k].clear()
                print('Chat cleared.');continue
            if msg=='/reveal':
                show=True;reveal();continue
            if msg.startswith('/same '):
                if not history[names[0]]:
                    print('Send a message first.');continue
                for k in names:history[k][-1]=msg[6:].strip()
                print('Last answer replaced in all three chats.');continue
            turn(msg)
    except (EOFError,KeyboardInterrupt):print()
if __name__=='__main__':start()
