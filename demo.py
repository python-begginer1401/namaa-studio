import io,wave
from piper import PiperVoice
from engine import render
voice=PiperVoice.load('/tmp/model.onnx')
spoken=iter(open("speech.txt").read().splitlines())
from piper.config import SynthesisConfig
def synth(text,_):
    buf=io.BytesIO()
    with wave.open(buf,'wb') as f:
        voice.synthesize_wav(next(spoken),f,syn_config=SynthesisConfig(length_scale=1.2,noise_scale=.35,noise_w_scale=.4))
    return buf.getvalue()

intro=('الإخلاص في العبادة','book',[])
segments=[
('بسم الله الرحمن الرحيم، والصلاة والسلام على محمد وآل محمد.',intro,.45),
('السلام عليكم ورحمة الله وبركاته.',intro,.35),
('سنتحدث في درسنا اليوم عن الإخلاص في العبادة.',intro,.45),
('الإخلاص هو أن يقصد الإنسان بعمله وجه الله تعالى،',('ما هو الإخلاص؟','heart',['أن يقصد الإنسان بعمله','وجه الله تعالى']),.15),
('وأن يبتعد عن الرياء وطلب مدح الآخرين.',('الإخلاص في العبادة','compare',['الإخلاص','الرياء','قصد وجه الله تعالى','طلب مدح الآخرين']),.4),
('ومن أمثلة الإخلاص أن يساعد الإنسان المحتاج',('مساعدة المحتاج','hands',[]),.1),
('دون أن ينتظر شكرًا أو ثناءً من أحد.',('مساعدة المحتاج','hands',['دون انتظار الشكر والثناء']),.45),
('وللإخلاص آثار جميلة في حياة الإنسان،',('آثار الإخلاص','map',[]),.1),
('فهو يمنح القلب الطمأنينة،',('آثار الإخلاص','map',['طمأنينة القلب']),.1),
('ويجعل الإنسان أكثر صدقًا مع نفسه.',('آثار الإخلاص','map',['طمأنينة القلب','الصدق مع النفس']),.45),
('وفي ختام درسنا، لنسأل أنفسنا،',('لنسأل أنفسنا','question',[]),.15),
('كيف يمكننا أن نجعل أعمالنا اليومية أكثر إخلاصًا؟',('كيف نجعل أعمالنا اليومية أكثر إخلاصًا؟','question',['نماء']),3)]
render('/tmp',{},segments,synth,lambda i,n:print(i,n,flush=True))
