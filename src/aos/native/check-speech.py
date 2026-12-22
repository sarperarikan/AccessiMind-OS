import wave,numpy as np
from pathlib import Path
def samples(path):
    with wave.open(str(path),'rb') as f:
        rate=f.getframerate()
        data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,f.getnchannels()).mean(axis=1)
    return data,rate

def env(data,rate):
    idx=(np.arange(int(len(data)*100/rate))*rate//100).astype(int)
    a=np.sqrt(np.add.reduceat(data**2,idx)[:-1]/np.diff(idx))
    return a

def compare(folder,lang):
    data,rate=samples(folder/(lang+'-boot.wav'))
    print(lang,rate,round(len(data)/rate,2),max(abs(data)),flush=True)
    sound=env(data,rate)
    ref=env(*samples(folder/('tr.wav' if lang=='tr' else 'en-us.wav')))
    window=np.lib.stride_tricks.sliding_window_view(sound,len(ref))
    scores=(window @ ref)/(np.linalg.norm(window,axis=1)*np.linalg.norm(ref)+1e-8)
    i=np.argmax(scores)
    print('match',round(scores[i],3),'time',i/100,'first',np.flatnonzero(sound>60)[:1]/100)
    if scores[i]<.72: raise ValueError('Startup voice not confirmed')
    with wave.open(str(folder/(lang+'-sample.wav')),'wb') as f:
        f.setparams((1,2,rate,0,'NONE','NONE'))
        f.writeframes(data[max(0,int(rate*(i/100-.1))):int(rate*(i+len(ref)+10)/100)].astype('<i2').tobytes())
if __name__=='__main__':
    for language in ('tr','en'):
        compare(Path('aos-evidence/voice14'),language)
