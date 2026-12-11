function estimate(model, fromLat, fromLon, toLat, toLon, hour, weekday) {
  const [a,b,c,d] = [fromLat,fromLon,toLat,toLon].map(v => v*Math.PI/180);
  const dy=c-a, dx=d-b;
  const h=Math.sin(dy/2)**2 + Math.cos(a)*Math.cos(c)*Math.sin(dx/2)**2;
  const km=12742*Math.asin(Math.sqrt(Math.min(1,h)));
  const bearing=Math.atan2(Math.sin(dx)*Math.cos(c),
    Math.cos(a)*Math.sin(c)-Math.sin(a)*Math.cos(c)*Math.cos(dx));
  const grid=6371*(Math.abs(dy)+Math.abs(dx)*Math.cos((a+c)/2));
  const x=[km,bearing,a,b,c,d,hour,weekday,grid];
  let log=model.base;
  for(const tree of model.trees){
    let row=tree[0];
    while(row.length>1){
      const [index,cut,left,right]=row;
      row=tree[x[index]<=cut?left:right];
    }
    log+=row[0];
  }
  return {seconds:Math.expm1(log),km};
}
