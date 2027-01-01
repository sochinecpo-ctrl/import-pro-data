    // Local screening: share summaries only. Registration does not prove applicability.
    async function review127(mark){
     const meta=source(),db=await obtain(meta)
     const result=look(db,mark)
     return {date:meta.ref.edition,portal:fts,count:result.items.length,
      matches:result.items.slice(0,12).map((x,i)=>({number:x.number,exact:i<result.strong,reason:reason(x)}))}
    }
