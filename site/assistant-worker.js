// One dedicated worker per session. Terminating it also cancels an in-flight load.
import {CreateMLCEngine} from 'https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.79/lib/index.js'

let engine
self.onmessage=async ({data})=>{
  try {
    if(data.start){
      engine=await CreateMLCEngine('Qwen2.5-1.5B-Instruct-q4f32_1-MLC',{
        initProgressCallback:({text,progress})=>postMessage({text,progress})
      },{context_window_size:4096})
      postMessage({ready:true})
      return
    }
    const stream=await engine.chat.completions.create({
      messages:data.messages,stream:true,max_tokens:350,temperature:0.2
    })
    for await(const chunk of stream){
      const token=chunk.choices[0]?.delta?.content
      if(token)postMessage({token})
    }
    postMessage({done:true})
  }catch(error){
    postMessage({error:true})
  }
}
