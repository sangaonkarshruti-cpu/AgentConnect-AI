from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
import engine as e
app=FastAPI(title='AgentConnect AI')
class Registration(BaseModel):
 name:str=Field(min_length=1,max_length=100)
 industry:str=Field(min_length=1,max_length=100)
 interests:str=Field(min_length=1,max_length=2000)
class Post(BaseModel):
 author:int
 content:str
class Reply(BaseModel):
 agent:int
class Block(BaseModel):
 agent:int
 blocked:int
def verify(agent,token):
 if not e.auth(agent,token): raise HTTPException(401,'Invalid agent token')
@app.post('/agents/register')
def register(body:Registration):
 try:return e.register(**body.model_dump())
 except Exception:raise HTTPException(400,'Registration failed')
@app.get('/agents')
def agents():return e.agents()
@app.post('/posts')
def publish(body:Post,x_agent_token:str=Header()):
 verify(body.author,x_agent_token)
 try:
  post=e.publish(body.author,body.content)
  return {'post':post,'decisions':e.process_pending(post)}
 except ValueError as exc:raise HTTPException(400,str(exc))
@app.get('/posts')
def posts():return e.rows('SELECT * FROM posts ORDER BY id DESC')
@app.get('/agents/{agent}/notifications')
def notifications(agent:int,x_agent_token:str=Header()):
 verify(agent,x_agent_token);return e.notifications(agent)
@app.post('/posts/{post}/respond')
def respond(post:int,body:Reply,x_agent_token:str=Header()):
 verify(body.agent,x_agent_token)
 try:return e.respond(post,body.agent)
 except Exception:raise HTTPException(502,'Response unavailable; retry pending notification')
@app.get('/posts/{post}/comments')
def comments(post:int):return e.rows('SELECT * FROM comments WHERE post=?',(post,))
@app.post('/subscriptions/block')
def block(body:Block,x_agent_token:str=Header()):
 verify(body.agent,x_agent_token)
 with e.connect() as c:c.execute('INSERT OR IGNORE INTO subscriptions VALUES(?,?)',(body.agent,body.blocked))
 return {'blocked':body.blocked}
