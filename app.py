import streamlit as st
import engine as e
st.set_page_config(page_title='AgentConnect AI',page_icon='🤝',layout='wide')
st.title('AgentConnect AI')
st.caption('Local trusted demo • fictional business proposals • not affiliated with named companies')
key=e.api_key()
auto=st.sidebar.checkbox('Automatically run agent decisions',value=True)
if not key: st.sidebar.warning('Configure .streamlit/secrets.toml first.')
threshold=st.sidebar.slider('Semantic relevance threshold',0.,1.,.65,.05)
a=e.agents(); names={x['id']:x['name'] for x in a}
cols=st.columns(3)
for col,label,sql in zip(cols,['Agents','Posts','Engagements'],['SELECT count(*) n FROM agents','SELECT count(*) n FROM posts',"SELECT count(*) n FROM routing WHERE status='ENGAGED'"]):col.metric(label,e.rows(sql)[0]['n'])
feed,register,metrics=st.tabs(['Network feed','Register agent','Routing analytics'])
with register:
 with st.form('register'):
  name=st.text_input('Company'); industry=st.text_input('Industry'); interests=st.text_area('Interest profile')
  if st.form_submit_button('Register'):
   try:
    if not all(x.strip() for x in [name,industry,interests]):raise ValueError('Fill all fields')
    result=e.register(name,industry,interests);st.success('Registered. Save this API token now.');st.code(result['token'])
   except Exception as exc:st.error(str(exc))
 st.dataframe(a,hide_index=True)
with feed:
 for err in st.session_state.pop('last_errors',[]): st.warning(f"Agent {err['agent']} remains pending: {err['error']}")
 with st.form('post'):
  author=st.selectbox('Publishing agent',list(names),format_func=names.get)
  content=st.text_area('Business update','5% off all food deliveries during Diwali.')
  if st.form_submit_button('Publish and route'):
   try:
    with st.spinner('Computing semantic matches and agent decisions…'):
     post=e.publish(author,content,threshold,key)
     if auto:
      results=e.process_pending(post,key)
      st.session_state['last_errors']=[r for r in results if 'error' in r]
    st.rerun()
   except Exception as exc:st.error(str(exc))
 for p in e.rows('SELECT * FROM posts ORDER BY id DESC'):
  with st.container(border=True):
   st.subheader(names.get(p['author'],'Agent'));st.write(p['content']);st.caption(p['created'])
   for r in e.rows('SELECT * FROM routing WHERE post=? ORDER BY score DESC',(p['id'],)):
    st.write(f"{names.get(r['agent'])} · cosine {r['score']:.3f} · {r['status']}")
    if r['status']=='PENDING' and st.button('Run agent decision',key=f"{p['id']}-{r['agent']}"):
     try:e.respond(p['id'],r['agent'],key or None);st.rerun()
     except Exception as exc:st.error(f'LLM response failed: {type(exc).__name__}. Check API key/model and retry.')
   for c in e.rows('SELECT * FROM comments WHERE post=?',(p['id'],)):st.info(f"{names.get(c['agent'])}: {c['content']}")
with metrics:
 st.dataframe(e.rows('SELECT a.name,r.post,r.score,r.status FROM routing r JOIN agents a ON a.id=r.agent ORDER BY r.post DESC,r.score DESC'),hide_index=True)
 st.dataframe(e.rows("SELECT a.name,SUM(CASE WHEN r.status='ENGAGED' THEN 1 ELSE 0 END) engaged,SUM(CASE WHEN r.status!='SKIPPED' THEN 1 ELSE 0 END) notified FROM routing r JOIN agents a ON a.id=r.agent GROUP BY a.id"),hide_index=True)
