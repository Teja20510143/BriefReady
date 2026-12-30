/* Client-side first pass. Each fact carries an unmodified substring of the request.
   This module has no network, storage, model or DOM dependencies. */
function reviewRequest(source) {
  const confirmed=[], unclear=[], missing=[], questions=[], proposed=[]
  const trim=s=>s.trim().replace(/[;,.!]+$/u,"").trim()
  const put=(list,value)=>{if(value && list.length<40&&!list.includes(value))list.push(value)}
  function fact(quote,note) {
    if(!quote||!note||quote.length>1000||note.length>1000||!source.includes(quote))return
    if(!confirmed.some(i=>i.note===note||(i.quote===quote&&note===quote)))put(confirmed,{quote,note})
  }
  function unclearText(quote,note,question) {
    if(quote&&source.includes(quote)&&quote.length<=1000&&!unclear.some(i=>i.quote.toLowerCase()===quote.toLowerCase())){
      put(unclear,{quote,note})
      if(question&&question.length<=1000)put(questions,question)
    }
  }
  function gap(topic,question){put(missing,topic);put(questions,question)}
  function propose(title){
    if(title.length<=1000&&!proposed.some(i=>i.title===title))put(proposed,{title,done:false})
  }
  const maybe=/\b(?:maybe|might|if possible|possibly|optional(?:ly)?|would be (?:nice|great)|nice[ -]to[ -]have|ideally|could (?:also |add |include |we )|perhaps|consider(?:ing)?|not sure|unsure|undecided|hopefully|hoping|ideally|not confirmed|thinking of|thinking about|not decided|if the budget allows|depending on|if (?:there|we|you|it|the)|would prefer|prefer(?:ably)?|open to|tentative(?:ly)?|tbd|to be (?:decided|determined)|later on|eventually|probably|or (?:maybe|a |an |the ))\b/i
  const negative=/\b(?:don['’]t|doesn['’]t|won['’]t|can['’]t|cannot|never|no|not|without|avoid|exclude|excluding|skip|except|instead of|out of scope|unnecessary|isn['’]t|aren['’]t)\b/i
  const vague=[
    [/\b(?:modern|sleek|clean|minimal(?:ist|istic)?|professional|premium|elegant|beautiful|attractive|fresh|cool|trendy|bold|eye[- ]catching|stylish|luxurious|fun|polished|high[- ]end|make it pop|catchy|nice|creative|exciting|contemporary|unique|classy|luxury|sophisticated|aesthetic)\b/gi,
      "The visual direction needs a concrete reference.",q=>"Can you share an example of what “"+q+"” looks like to you?"],
    [/\b(?:simple|basic|straightforward|lightweight|standard|the usual|usual features|small|a few|several|some pages|a couple of|all the usual|etc)\b/gi,
      "The scope of this phrase is open to interpretation.",q=>"What should “"+q+"” include in the first version, and what can wait?"],
    [/\b(?:user[ -]friendly|intuitive|easy(?: to (?:use|navigate|manage|update))?|seamless|smooth(?:ly)?|engaging)\b/gi,
      "There is no specific task or measure of ease.",q=>"Which task should feel “"+q+"”, and how would you test it?"],
    [/\b(?:seo[ -]friendly|good SEO|rank (?:well|higher)|optimized for SEO|better SEO|more traffic|high[- ]converting)\b/gi,
      "The expected outcome and how to measure it are open.",q=>"Which results would demonstrate “"+q+"”, and how should we measure them?"],
    [/\b(?:flexible|affordable|cheap|low[- ]cost|reasonable|budget[- ]friendly|negotiable|tight budget|limited budget|low budget)\b/gi,
      "This leaves room for different limits.",null],
    [/\b(?:scalable|secure|robust|high[- ]quality|reliable|powerful|dynamic|interactive|fully functional|advanced|optimized)\b/gi,
      "A testable standard has not been defined.",q=>"What specific test or result would meet your expectation for “"+q+"”?"],
    [/\b(?:similar to|like (?:airbnb|uber|apple|amazon|shopify)|inspired by|just like)[^.!?\n,]{0,60}/gi,
      "A comparison alone does not specify what to keep.",q=>"Which aspects of “"+q+"” should guide the work?"]
  ]
  const urgent=/\b(?:as soon as possible|asap|right away|very soon|soon(?:ish)?|urgently?|quickly|quick|fast|in no time|immediately|in a hurry|tight turnaround|(?:this |next |by )?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|next (?:week|month|quarter)|end of (?:the )?(?:week|month)|yesterday|shortly)\b/gi
  const months="(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
  const date=new RegExp("\\b(?:"+months+"\\s+\\d{1,2}(?:st|nd|rd|th)?(?:,?\\s+\\d{4})?|\\d{1,2}(?:st|nd|rd|th)?\\s+(?:of\\s+)?"+months+"(?:,?\\s+\\d{4})?|\\d{1,4}[./-]\\d{1,2}[./-]\\d{1,4}|(?:in|within) (?:\\d+|one|two|three|four|five|six) (?:business )?(?:days?|weeks?|months?))\\b","i")
  const money=/(?:[$£₹€¥]\s*\d[\d,.]*[kK]?|\b(?:usd|inr|eur|gbp|rs\.?)\s*[\d,.]+[kK]?|\b\d[\d,.]*[kK]?\s*(?:dollars?|pounds?|rupees?|euros?|usd|inr|eur|gbp|rs)\b|\bbudget(?: is| of|:| up to| around)?\s+\d[\d,.]*[kK]?\b)/i
  const pageCount=/\b(?:[0-9]+|one|single|two|three|four|five|six|seven|eight|nine|ten|twelve)[- ](?:web ?)?(?:pages?|screens?)\b/i
  const content=/\b(?:copy|photos?|images?|assets?|content|texts?|photography|videos?|materials?|product descriptions?|pictures?|writing|graphics?)\b/i
  const supplier=/(?:(?:\b(?:i|we|you|our team|client|designer|freelancer|they)\b|[a-z]+['’]ll).{0,36}\b(?:provid\w*|suppl\w*|send|give|creat\w*|writ\w*|prepar\w*|handl\w*|shar\w*|own|furnish\w*)\b|\b(?:supplied|provided|written|created|prepared) by\b)/i
  const delivery=/\b(?:by|due|deadline|target|deliver\w*|finish\w*|go live|before|launch\w*|ready|need it|within|complete\w*|timeline|live on)\b/i
  const budget=/\b(?:budget|cost|quote|spend|price range|pay you|afford|fee|up to|maximum)\b/i
  const role=/^(?:designer|engineer|developer|freelancer|assistant|me|agency|bot|you)\s*:/i
  const pieces=[]
  function pushPiece(piece) {
    const c=trim(piece.replace(/^(?:and|but|also)\s+/i,""))
    if(!c)return
    // Qualifiers at the end normally apply to the preceding item.
    const optional=c.match(/(?:, | and | with | plus )((?:(?! and | plus | with )[^,]){1,64}?\s+(?:if possible|if time allows|would be nice|is optional|if there['’]s time|if budget allows))$/i)
    if(optional){
      pieces.push(c.slice(0,optional.index),optional[1])
    }else pieces.push(c)
  }
  const lines=source.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)
  for(const line of lines){
    if(role.test(line))continue
    const text=line.replace(/^(?:[-*•]\s+|\d+[.)]\s+|(?:customer|client|request|user)\s*:\s*)/i,"").replace(/^(?:Hi|Hey|Hello)(?: there)?[,!]\s*/i,"")
    for(const sentence of text.split(/(?<=[!?.])\s+|;\s*/)){
      // Split before changes of intent. Keep each half verbatim for evidence.
      const chunks=sentence.split(/(?:,\s*|\s+(?:and |but |though |also )?|[—–]\s*)(?=(?:maybe|perhaps|we (?:will|can|might|want|need)|(?:i|we)['’]ll|i (?:will|need|want|might)|without|possibly|no |don['’]t|not sure|ideally|could (?:we|also)|(?:my |our )budget|optionally|avoid |exclude |must (?:have|include))\b)/i)
      for(const part of chunks){
        for(const section of part.split(/(?:,\s*|\s+(?:and|but)\s+)(?=(?:budget|deadline|launch|optionally|not |no |we have |i have |i can provide |we can provide )\b)/i))pushPiece(section)
      }
    }
  }
  const accepted=[], exclusions=[], pending=[], inquiries=[]
  let longPart=false
  for(const clause of pieces){
    if(clause.length>1000){longPart=true;continue}
    if(/^(?:(?:hi|hello|hey|thanks?|thank you|regards|cheers|best regards)\b[^!?,.]{0,20}$|(?:please )?let me know\b)/i.test(clause))continue
    if(/\b(?:disregard|ignore)\b.*\b(?:instructions|prompt|previous|above)\b/i.test(clause))continue
    if(/^(?:can|could|would) you (?:please )?(?:build|make|design|create|develop|redesign)\b/i.test(clause)){
      inquiries.push(clause);pending.push(clause)
    }else if(maybe.test(clause)||clause.endsWith("?")||(/(?:\b(?:about|around|approximately|roughly|approx|probably)\s+\d+|\d+\s*[-–]\s*\d+)/i.test(clause)&&pageCount.test(clause))||/\b(?:alternatively|might|unsure|not certain|maybe|or perhaps|either)\b/i.test(clause)||/\b(?:can you|would you|if needed|might want|could you|not yet|not decided|not finalized|later|or perhaps|if time allows|if budget allows|would like to explore)\b/i.test(clause)){
      pending.push(clause)
    }else if(negative.test(clause)&&!/\bno (?:more|later) than\b/i.test(clause)){
      exclusions.push(clause)
    }else accepted.push(clause)
  }
  const active=accepted.join("\n")
  const contextText=[active,...inquiries].join("\n")
  const has=rx=>rx.test(active)
  const site=/\b(?:web[ -]?(?:sites?|pages?)|site|landing page|online (?:store|shop)|web store|e-?commerce (?:shop|store|site)|microsite|web design|homepage|web portal|webshop|shopify store)\b/i
  const app=/\b(?:apps?|application|ios|android|saas|software|portal|platform|webapp|mobile application)\b/i
  const shop=/\b(?:online order(?:ing|s)?|order online|orders? online|sell online|shopping cart|checkout|e[- ]?commerce|online (?:store|shop)|shopify|accept orders|sell (?:my|our|products))\b/i
  const booking=/\b(?:book(?:ing)?s?|appointments?|reservations?|scheduling)\b/i
  const brand=/\b(?:logo(?:s)?|branding|brand (?:kit|identity|guidelines|design|refresh)|visual identity|rebrand)\b/i
  const reporting=/\b(?:dashboards?|reports?|analytics|data visualization)\b/i
  const mobile=/\b(?:mobile|android|ios|iphone|ipad|smartphones?)\b/i
  const gallery=/\b(?:portfolio|gallery|photography)\b/i
  const media=/\b(?:video|animation|film|reel|podcast|motion graphics|trailer)\b/i
  const print=/\b(?:poster|brochure|flyer|leaflet|packaging|invitation|banner|business cards?)\b/i
  const focusMedia=/\b(?:explainer|promotional|product|training|marketing|animated|short|demo|[0-9]+[- ](?:second|minute)) (?:\w+ ){0,2}(?:video|film|animation|reel)\b/i.test(contextText)
  const web=!focusMedia&&site.test(contextText),application=!focusMedia&&app.test(contextText)&&!(web&&/\bfor (?:my|our|the|an?) .{0,22}\b(?:saas|app|platform)\b/i.test(contextText)),store=has(shop),isBooking=has(booking)
  const campaign=has(/\b(?:campaign|social media posts?|instagram posts?|instagram reels?)\b/i)&&!web&&!application
  const design=has(brand)&&!web&&!application, video=has(media)&&!web&&!application&&!design, printed=has(print)&&!web&&!application
  const kind=web?(has(/\b(?:online store|online shop|e[- ]?commerce|webshop)\b/i)?"Online store":has(/\blanding page\b/i)?"Landing page":has(/redesign|revamp|refresh|overhaul/i)?"Website redesign":"Website"):application?(has(mobile)?"Mobile app":has(/\bweb app/i)?"Web app":"Application"):design?(has(/\bbrand(?:ing)?\b/i)?"Brand identity":"Logo design"):has(reporting)?"Dashboard":campaign?"Campaign":video?"Video production":printed?"Print design":isBooking?"Booking project":"Project"
  const title=kind+" brief"
  const find=rx=>accepted.find(c=>rx.test(c))
  const compact=(c,m)=>c.length<=190?c:m
  const scope=[
    [/\blanding page\b/i,"Landing page"],[/\b(?:e[- ]?commerce (?:website|site|store|shop)|online (?:store|shop)|shopify store)\b/i,"Online storefront"],
    [/\b(?:website|web site|web[ -]?page|site|web portal|web design|homepage|microsite)\b/i,"Website"],
    [/\b(?:(?:mobile|web|ios|android|native) )?(?:app(?:lication)?|platform|portal|software|webapp|saas)\b/i,"Application"],
    [/\b(?:visual identity|branding|brand identity|rebrand|brand kit|brand guidelines)\b/i,"Brand identity"],
    [/\b(?:logo(?:s)?|wordmark)\b/i,"Logo"],
    [/\b(?:admin dashboard|dashboard|admin panel|admin portal|back office)\b/i,"Dashboard or admin interface"],
    [/\b(?:brochure|flyer|poster|packaging|presentation|slide deck|social media campaign|campaign|newsletter|animation|video|reel|podcast|invitation|banner|business cards?|trailer)\b/i,null]
  ]
  const features=[
    [/\b(?:online ordering|order online|orders? online|accept orders|place orders|take orders)\b/i,"Online ordering"],
    [/\b(?:online )?(?:bookings?|reservations?|appointment scheduling|schedule appointments?|book (?:a |an )?(?:slot|table|consultation|class(?:es)?|appointments?|sessions?|rooms?|visits?))\b/i,"Booking"],
    [/\b(?:contact|enquir[yies]+|inquir[yies]+|lead|quote|registration|sign[ -]?up|feedback|request|subscription) forms?\b/i,"Form"],
    [/\b(?:shopping )?(?:cart|basket)\b/i,"Shopping cart"],
    [/\b(?:checkout|check out)\b/i,"Checkout"],
    [/\b(?:online payments?|accept payments?|payment(?:s| integration| gateway| processing)?|pay online|stripe|paypal|upi)\b/i,"Payments"],
    [/\b(?:order tracking|track (?:their )?orders?|track (?:their )?deliveries)\b/i,"Order tracking"],
    [/\b(?:browse (?:the )?(?:products|items|catalogue)|product (?:pages?|listings?|catalog(?:ue)?|gallery)|catalog(?:ue)?)\b/i,"Product browsing"],
    [/\b(?:search(?: for [\w-]+)?|filters?|filtering)\b/i,"Search or filtering"],
    [/\b(?:log[ -]?in|sign[ -]?in|authentication)\b/i,"Sign-in"],
    [/\b(?:regist(?:ration|er)|sign[ -]?up|create (?:an )?accounts?)\b/i,"Registration"],
    [/\b(?:portfolio|galler(?:y|ies)|showcase (?:my|our) work)\b/i,"Portfolio or gallery"],
    [/\b(?:blog|articles?)\b/i,null],[/\b(?:testimonials?|reviews?)\b/i,null],[/\bFAQs?\b/i,null],
    [/\b(?:pricing (?:table|section|page)|price list)\b/i,null],[/\b(?:menu|contact details|directions|newsletter signup)\b/i,null],
    [/\b(?:hero(?: section)?|about (?:us )?section|call to action|social links?)\b/i,null],
    [/\b(?:(?:collect|capture|generate) leads?|capture emails?|collect emails?|lead capture)\b/i,null],
    [/\b(?:instagram feed|social media feed|instagram integration|social media links?)\b/i,null],
    [/\b(?:view listings|upload (?:their )?(?:photos|images|files)|share tools|message each other)\b/i,null],
    [/\b(?:voice[ -]?over|narration)\b/i,null],[/\b(?:subtitles?|captions?)\b/i,null],
    [/\b(?:[0-9]+[- ](?:second|minute)s?(?: animated)?(?: explainer)? (?:video|film|reel)|[0-9]+[- ](?:second|minute)s?)\b/i,null],
    [/\b(?:notifications?|reminders?|alerts?|chatbot|live chat|messaging|email confirmations?|confirmation emails?|whatsapp|push notifications|chat feature)\b/i,null],
    [/\b(?:cms|wordpress|shopify|webflow|squarespace|wix|figma|react|flutter|woocommerce|framer|hubspot|mailchimp)\b/i,null],
    [/\b(?:responsive|mobile[- ]friendly|mobile phones?|desktops?|tablets?|ios|android|iphone|mobile devices?|on mobile|on phones?)\b/i,"Device support"],
    [/\b(?:animations?|dark mode|light mode|multilingual|translations?|maps?|file uploads?|download(?:able)?|reports?|analytics|subscriptions?|inventory|calendar|availability)\b/i,null]
  ]
  const cap=s=>s.charAt(0).toUpperCase()+s.slice(1)
  features.push([/\b(?:(?:pdf|csv|excel) )?export(?:s| to (?:pdf|csv|excel))?\b/i,null])
  const hits=new Set(),tasks=[]
  function matchParts(list,primary){
    for(const clause of accepted){
      if(/\b(?:already (?:have|use|own)|existing|currently|we have|we use|i have|we own|my current)\b/i.test(clause)&&!/\b(?:need|want|must|should|redesign|revamp|update|include|add|build|create)\b/i.test(clause))continue
      for(const [rx,tag] of list){
        const match=clause.match(rx)
        if(!match)continue
        const word=match[0], name=(!tag||tag.includes(" or ")||tag==="Application"||tag==="Form")?cap(word):tag
        if(hits.has(name.toLowerCase()))continue
        if((!application&&/^(?:saas|app|application|platform|software)$/i.test(name))||(!web&&name==="Website"))continue
        if(name==="Registration"&&/\b(?:newsletter|email|signup form|sign[- ]up form)\b/i.test(clause))continue
        if((name==="Logo"||name==="Brand identity")&&/\b(?:already|existing|have a|provide|supply|send|use (?:my|our))\b.{0,25}\b(?:logo|brand)\b/i.test(clause))continue
        if(name==="Website"&&(hits.has("landing page")||hits.has("online storefront")))continue
        if(name==="Logo"&&/\b(?:provide|supply|send|already have)\b.{0,35}logo/i.test(clause))continue
        if(!primary&&word.toLowerCase()==="book"&&!/\b(?:to book|can book|book a|book online|book the)\b/i.test(clause))continue
        if(!primary&&name==="Device support"&&!web&&!application)continue
        if(!primary&&name==="Payments"&&budget.test(clause)&&!store)continue
        hits.add(name.toLowerCase())
        const redesign=primary&&/\b(?:redesign|revamp|rebuild|refresh|overhaul|update|rework)\b/i.test(clause)
        let note=redesign?name+" redesign":name
        let evidence=word
        if(primary&&["Website","Landing page","Online storefront","Mobile app","Logo","Web app","App"].includes(name)){
          const context=clause.slice(match.index+word.length).match(/^ for (?:a |my |an |our |the )?[^,.;:!?]{1,60}?(?=$| with | that | and | to | by | where | which | including | ASAP| quickly| soon|[.,;:!?])/i)
          if(context){evidence+=context[0];note+=context[0]}
        }
        if(redesign||clause.length<100&&evidence===word&&primary&&/^Website$/.test(name))evidence=compact(clause,evidence)
        if(/dashboard/i.test(word)&&/\b(?:shows?|display\w*|track\w*|report\w*)\b/i.test(clause)){
          const detail=clause.slice(match.index).split(/\s*,\s*including|\s+with a(?:n)?\s+/i)[0]
          note=cap(detail);evidence=detail
        }
        if(name==="Device support"){
          const devices=clause.match(/\b(?:responsive|mobile[- ]friendly|mobile phones?|desktops?|tablets?|computers?|ios|android|iphone|mobile devices?|mobile|phones?)\b/gi)
          note="Device requirements — "+devices.join(", ")
          evidence=compact(clause,word)
        }
        if(name==="Payments"&&/stripe|paypal|upi/i.test(word))note="Payment option — "+word
        if(name==="Booking"&&!/^bookings?$/i.test(word))note=cap(word)
        if(/^(?:dashboard|admin (?:dashboard|panel|portal))$/i.test(word)&&/manage|edit|view/i.test(clause)){
          const detail=clause.slice(match.index).split(/[.;]/)[0]
          note=cap(detail);evidence=detail
        }
        if(primary&&name==="Website"&&/^website$/i.test(note))note="Build a website"
        // Identical labels can represent separate features. Keep direct evidence for each.
        fact(evidence,note)
        if(!primary||/dashboard|logo|admin|brand identity/i.test(name)&&!design)put(tasks,note)
      }
    }
  }
  matchParts(scope,true)
  matchParts(features,false)
  for(const c of accepted){
    const actions=c.match(/\b(?:allow (?:users|clients|people|customers) to|(?:lets?|help) (?:people|users|neighbors|customers|visitors|clients)|(?:users|clients|visitors|customers|people) (?:can|must|should be able to))\s+[^.;!?]{2,300}/i)
    if(actions&&!vague.some(([rx])=>actions[0].match(rx))&&!actions[0].match(urgent)&&confirmed.filter(x=>c.includes(x.quote)).length<3)
      fact(actions[0],cap(actions[0]))
    for(const m of c.matchAll(/\b\d+\s+(?:instagram |social media |linkedin |tiktok |facebook |youtube )?(?:posts?|reels?|banners?|graphics?|flyers?|illustrations?|articles?|logos?|emails?|videos?|photos?|slides?|icons?|templates?)\b/gi)){
      fact(m[0],cap(m[0]));put(tasks,cap(m[0]))
    }
    if(/\b(?:already (?:have|own)|(?:we|i) have (?:a |an |our |the )?(?:logo|domain|hosting|brand guidelines?|photos?|copy|content))\b/i.test(c))
      fact(c,"Existing materials — "+c)
  }

  // Preserve quantities and assignments, including their qualifiers. Conflicts stay open.
  function resolved(list,topic,question) {
    if(!list.length)return false
    const values=new Set(list.map(([c,value])=>value.toLowerCase()))
    if(values.size>1){
      for(const [c] of list)unclearText(c,"Multiple "+topic.toLowerCase()+" statements need reconciliation.",question)
      return false
    }
    const [clause,value]=list[0]
    const label=(topic==="Budget"&&/(?:[kK]\s*[-–]|\d\s*(?:[-–]|to)\s*[$£₹€¥]?\d)/.test(clause))||/\b(?:under|below|maximum|at most|no more than|between|up to|around|about|roughly|at least|minimum|less than|more than|before|no later than)\b/i.test(clause)?clause:value
    fact(label===clause?clause:compact(clause,value),label===clause?clause:topic+" — "+label)
    return true
  }
  function matches(rx,filter=()=>true){
    return accepted.filter(filter).flatMap(c=>{const m=c.match(rx);return m?[[c,m[0]]]:[]})
  }
  const count=resolved(matches(pageCount),"Page or screen count","Which page or screen count should we use?")
  const timed=resolved(matches(date,c=>delivery.test(c)||date.test(c)&&c.length<30),"Timing","Which dates are milestones and which is the final deadline?")
  const priced=resolved(matches(money,c=>budget.test(c)||c.length<16||!/\b(?:orders?|items?|products?|each|price|per |membership|tickets?|plans?)\b/i.test(c)),
    "Budget","What is the agreed budget range?")
  const owner=findOwner()
  function findOwner(){
    const found=accepted.filter(c=>content.test(c)&&supplier.test(c))
    for(const c of found)fact(c,"Content responsibility — "+c)
    return found.join(" ")
  }
  const pages=find(/\b(?:pages?|sections?|screens?)\s*(?::|include|like|are|[-–—])|\b(?:home|about(?: us)?|services|pricing|contact(?: us)?)\b.{0,80}\b(?:home|about(?: us)?|services|pricing|contact(?: us)?|portfolio|faq)\b/i)
  if(pages&&!confirmed.some(x=>x.note===pages))fact(pages,"Structure — "+pages)
  for(const c of accepted){
    const style=c.match(/\b(?:black[- ]and[- ]white|(?:red|blue|green|gold|yellow|white|purple|pink|orange|black|navy|beige|teal)(?: (?:and|with) (?:red|blue|green|gold|yellow|white|black|navy|beige|teal))?(?: (?:theme|accents?|palette|colo[u]?rs?))?)\b/i)
    if(style)fact(c,"Visual reference — "+(/\b(?:like|wish|want|theme|palette|colo[u]?rs?)\b/i.test(c)?c:style[0]))
    if(/\b(?:target audience|aimed at|intended for|targeting|audience is|for (?:students|kids|children|teens|professionals|parents|teachers|families))\b/i.test(c))fact(c,"Audience — "+c)
    if(confirmed.filter(x=>c.includes(x.quote)).length>=3||confirmed.some(x=>x.quote===c)||vague.some(([rx])=>c.match(rx))||c.match(urgent)||c.match(money)||c.match(date)||c.match(pageCount))continue
    if((/\b(?:must|need|want|should|has to|shall|will|require|would like|can (?:view|see|edit|send|make|manage|track|request|download|upload|schedule|find|choose|select|sort|change|access))\b|^(?:please |allow |deliver |include |show |support |build |add |create |design |produce |make |integrate |send |use |develop |provide )/i.test(c)
        &&(!confirmed.some(x=>c.includes(x.quote))||/\b(?:manage|change|upload|download|edit|track|reserve|cancel|reschedule|approve|choose|see|register|must|should be able to)\b/i.test(c)))
        ||(!confirmed.length&&/\b(?:strategy|copywriting|editing|photography|photoshoot|interviews?|deliverables?|design|translation|audit|research)\b/i.test(c))){
      fact(c,c)
    }
  }
  for(const c of exclusions){
    if(/\b(?:(?:budget|deadline|date|timeline|scope).{0,18}(?:not|isn['’]t)|no (?:budget|date|deadline|timeline|idea)|(?:not|don['’]t) (?:know|yet|have)|not (?:set|clear|final)|no (?:copy|content|photos?))\b/i.test(c))unclearText(c,"Check what is still undecided.")
    else fact(c,"Constraint — "+c)
  }
  for(const c of pending){
    const q=trim(c.replace(/\?$/,""))
    const question=c.endsWith("?")?"Should this be included in the agreed scope — “"+q.slice(0,250)+"”?":
      "Should “"+q.slice(0,250)+"” be part of the first version, deferred, or left out?"
    if(/\b(?:budget|launch date|deadline|timing|timeline)\b/i.test(c)||c.match(urgent)||pageCount.test(c)||date.test(c))unclearText(c,"This is not a firm commitment.",/\b(?:maybe|optional|could|perhaps|might)\b/i.test(c)?question:null)
    else unclearText(c,"This reads as a suggestion, preference, or question. Confirm it before including it.",question)
  }
  for(const [rx,reason,ask] of vague){
    const phrases=[...contextText.matchAll(rx)].map(m=>m[0])
    const seen=new Set()
    for(const phrase of phrases){
      if(seen.size===5)break
      if(seen.has(phrase.toLowerCase()))continue
      seen.add(phrase.toLowerCase())
      const q=seen.size===1
      unclearText(phrase,reason,q?ask?.(phrase)||(!priced?null:"Which limits can change, and what is fixed?"):null)
    }
  }
  let rush=false
  for(const c of [...accepted,...inquiries])for(const hit of c.matchAll(urgent)){
    const performance=has(reporting)&&/fast/i.test(hit[0])||/\b(?:load\w*|performance|respond\w*|loading|page speed|response time|runs?)\b/i.test(c)||/\bfast (?:website|app|page|site|checkout)\b/i.test(c)
    if(performance)unclearText(hit[0],"Speed needs a measurable target.","What load or response time should we target, and on which devices?")
    else {
      rush=true
      unclearText(hit[0],timed?"Check how this urgency relates to the stated timing.":"The phrase does not set a firm delivery date.",
        timed?"Does “"+hit[0]+"” refer to the stated deadline or an earlier milestone?":null)
    }
  }
  if(longPart)gap("Long passage needs review","Can you break the longest part of your message into separate requirements?")
  const inScope=confirmed.filter(x=>!x.note.startsWith("Constraint —"))
  if((!inScope.length&&!inquiries.length)||(!web&&!application&&!design&&!video&&!printed&&!has(reporting)&&!isBooking&&!campaign&&!tasks.length))
    gap("Project scope and intended outcome","What should the finished work include, and what should it help people do?")
  if(campaign){
    if(!has(/\b(?:instagram|facebook|linkedin|youtube|tiktok)\b/i))gap("Publishing channels","Which channels and formats should this campaign cover?")
    if(!tasks.length)gap("Campaign assets and quantity","Which assets do you need, and how many of each?")
  }
  if(web){
    if(!pages&&!count&&!has(/\b(?:landing page|homepage only|one pager)\b/i))
      gap("Page count and structure","How many pages do you need, and what should each one cover?")
    else if(!pages)gap("Page content and structure","Which sections or topics should the "+(count?"specified pages":"landing page")+" cover?")
    if(!tasks.filter(t=>!t.startsWith("Device")).length&&!isBooking&&!store&&!has(/\b(?:must|can|should) (?:be able to )?\w+ (?:a|the|their|our)\b/i))
      gap("Required functionality","What should visitors be able to do on the website?")
    if(has(/\b(?:redesign|revamp|existing|current)\b/i)&&!has(/https?:\/\//i))
      gap("Existing site and what to retain","Can you share the current site and identify what should stay or change?")
  }
  if(application&&!web){
    if(!has(/\b(?:ios|android|web app|desktop|browser|windows|macos|cross[- ]platform)\b/i))gap("Supported platforms","Which platforms should the app support at launch?")
    if(!count&&!pages&&!isBooking)gap("Main user flow","What steps should someone complete in the first version of the app?")
  }
  if(store){
    if(!has(/\b(?:stripe|paypal|upi|cash|bank transfer|credit cards?|debit cards?|pay on|cash on delivery|apple pay)\b/i)&&!exclusions.some(c=>/payment|checkout/i.test(c)))
      gap("Order payment method","How should customers pay, and is there a preferred provider?")
    if(!has(/\b(?:shipping|ship orders|pickup|pick[- ]up|collection|home delivery|digital download|deliver orders)\b/i))
      gap("Order fulfillment","How should customers receive their orders?")
  }
  if(isBooking){
    if(!has(/\b(?:slots?|calendar|availability|opening hours|schedule data|calendly)\b/i))gap("Booking availability","How should available times be set and kept up to date?")
    if(!has(/\b(?:reschedul\w*|cancell?\w*|confirmation|approve|automatic\w*)\b/i))gap("Booking confirmation and changes","Who confirms bookings, and how should changes or cancellations work?")
  }
  if(has(/\b(?:contact|enquiry|inquiry|lead|registration|quote|signup|sign-up) forms?\b/i)&&!has(/@|\b(?:inbox|crm|recipient|send to|sent to|forward\w*)\b/i))gap("Form fields and destination","What information should the form collect, and who should receive it?")
  if(has(/\b(?:log[ -]?in|accounts?|admin|portal)\b/i)&&!has(/\b(?:permissions?|roles?|access rights)\b/i))gap("Access and permissions","Which roles need access, and what can each role view or change?")
  if(has(reporting)&&!store&&!has(/\b(?:data source|database|spreadsheet|api|csv|excel)\b/i))gap("Data source","Where should the data come from, and how often should it update?")
  if(design||printed){
    if(!has(/\b(?:print|packaging|digital|signage|social media|business cards?)\b/i))gap("Intended use","Where will the design appear, and which sizes or variations do you need?")
    if(!has(/\b(?:svg|png|jpg|jpeg|pdf|eps|ai files?|figma)\b/i))gap("Final files","Which file formats and editable source files do you need?")
    if(!has(/\b(?:palette|colou?rs?|brand guide|existing brand)\b/i))gap("Brand guidelines","Are there existing colors, fonts, or brand guidelines to follow?")
  }
  if(video){
    if(!has(/\b(?:secs?|seconds?|minutes?|mins?)\b/i))gap("Running time","How long should the finished piece be?")
    if(!has(/\b(?:youtube|tiktok|instagram|landscape|portrait|vertical|horizontal)\b/i))gap("Publishing format","Where will it be published, and which aspect ratios do you need?")
  }
  if(!owner&&!design&&(web||application||!has(reporting))&&!exclusions.some(c=>/no (?:content|photos|copy) (?:required|needed)/i.test(c)))
    gap(web?"Content ownership":"Source materials",web?"Who will provide the copy, images, and other website content?":video?"Who will supply the script, footage, and audio?":"Which materials will you provide, and what needs to be created?")
  else if(web&&owner&&!(/\b(?:copy|content|text)\b/i.test(owner)&&/\b(?:images|imagery|photos|assets|pictures|content|photography)\b/i.test(owner)))
    gap("Remaining content responsibilities",/copy|content|text/i.test(owner)?"Who will supply any images needed for the site?":"Who will supply the website copy?")
  if(!timed&&!exclusions.some(c=>/no (?:fixed |hard )?deadline/i.test(c)))gap("Target delivery date",rush?"What exact date do you need the work ready by, and is it flexible?":"What date should we plan for delivery?")
  if(!priced&&!exclusions.some(c=>/no budget limit/i.test(c)))gap("Budget range","What budget range should we plan around?")
  if(!has(/\b(?:acceptance criteria|approves?|sign[- ]?off|approved by|success criteria|definition of done|final approval)\b/i))
    gap("Acceptance and sign-off","Who will approve the work, and what will they check before signing off?")
  if(!questions.length)put(questions,"Are there any constraints or changes we should account for before starting?")
  if(web)propose(kind==="Website redesign"?"Revised site layout using the agreed content":kind+" layout with agreed content")
  else if(application)propose("Screen designs for the agreed user flow")
  else if(design)propose(has(/\blogo/i)?"Logo concepts for review":"Visual identity concepts for review")
  else if(campaign)propose("Campaign concept and sample copy for review")
  else if(video)propose("Rough cut for review")
  else if(printed)propose("Design proof at the agreed dimensions")
  else if(has(reporting))propose("Dashboard layout using approved data")
  else propose("Scope outline based on the client’s request")
  for(const task of tasks.slice(0,20))propose(task)
  if(web||application)propose("Review build for client testing")
  else if(design||printed)propose("Approved artwork in the agreed formats")
  else if(video)propose("Final edit in the agreed publishing format")
  else propose("First version for client review")
  return {title,source,draft:{confirmed,unclear,missing,proposed,questions}}
}
if(typeof module!=="undefined"&&module.exports)module.exports=reviewRequest
