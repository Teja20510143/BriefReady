const base="http://127.0.0.1:8000/"
document.querySelector("button").onclick=async()=>{
 try{
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true})
 const [{result}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:()=>window.getSelection().toString()})
 if(!result.trim()||result.length>12000)throw Error()
 await chrome.tabs.create({url:base+"#capture="+encodeURIComponent(result)})
 window.close()
 }catch{document.querySelector("#msg").textContent="Select 1–12,000 characters on a regular web page."}
}
