import {getLlama,LlamaChatSession} from 'node-llama-cpp'
import {readFileSync} from 'node:fs'
const {question,choices}=JSON.parse(readFileSync(0,'utf8'))
const llama=await getLlama({gpu:false,build:'never'})
const model=await llama.loadModel({modelPath:'model.gguf'})
const context=await model.createContext({contextSize:2048,threads:4})
const session=new LlamaChatSession({contextSequence:context.getSequence(),systemPrompt:'Choose the passage that best answers the question. Output only its number.'})
const result=await session.prompt(choices.map((v,i)=>String(i+1)+'. '+v).join('\n')+'\nQuestion: '+question+'\nPassage number:',{maxTokens:3,temperature:0})
console.log(result.trim())
await llama.dispose()
