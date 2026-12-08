"""Conservative metadata matching for shared prerequisite topics."""
import re
GENERAL={
 'basic backend development':('Backend Development',('backend development','backend developer')),
 'git and terminal usage':('Git command line',('git command line','git commands','git terminal')),
 'rest api knowledge':('REST API',('rest api','restful api')),
 'streamed & unstreamed responses':('LLM response streaming',('llm streaming','streaming responses','response streaming','streaming llm')),
 'reasoning vs standard models':('LLM reasoning models',('reasoning models','reasoning llm')),
}
def normalize(s):
 return ' '.join(re.findall(r'[\w+#]+',s.casefold()))
def general(skill,topic):
 return GENERAL.get(topic.strip().casefold()) if normalize(skill) in ('ai agents','ai agent developer') else None
def general_score(skill,topic,title):
 rule=general(skill,topic)
 if not rule:return 0
 text=set(normalize(title).split())
 generic={'llm','llms','model','models','development','knowledge','basic','standard','usage','command','line'}
 scores=[]
 for phrase in (rule[0],*rule[1]):
  words=set(normalize(phrase).split())
  if words==text:scores.append(100)
  elif words<=text:scores.append(75)
  elif (words & text)-generic:scores.append(35)
 return max(scores,default=0)
def queries(skill,topic,chapter=''):
 rule=general(skill,topic)
 if rule:return list(dict.fromkeys([rule[0],*rule[1]]))
 short=re.sub(r'\b(?:understand the basics|learn the pre-requisites|basics of|basic|basics|introduction to|knowledge|overview of)\b',' ',topic,flags=re.I)
 short=' '.join(short.split()) or topic
 short=re.sub(r'^(?:of|the|to)\s+','',short,flags=re.I)
 short=re.sub(r'\b(?:and|vs|versus)\b|&',' ',short,flags=re.I)
 short=' '.join(short.split()) or topic
 words=[w for w in normalize(short).split() if w not in set(normalize(skill).split())|{'the','of','in','for','to','with','and','basic','basics','using','learn','understand','introduction','overview'}]
 return list(dict.fromkeys([f'{skill} {short}',short,f'{skill} {topic}',f'{short} {skill}',*(f'{skill} {w}' for w in words),*words]))
