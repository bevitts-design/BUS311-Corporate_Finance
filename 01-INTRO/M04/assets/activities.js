(() => {
  const deck = document.querySelector('deck-stage');
  deck.addEventListener('slideIndexChanged', () => {deck.scrollTop=0});
  document.querySelectorAll('[data-interactive], [data-teach]').forEach(panel=>panel.addEventListener('click',e=>e.stopPropagation()));
  const steps = {
    factors: ['Net margin measures net income per sales dollar.', 'Turnover measures sales per dollar of average assets.', 'The multiplier measures average assets per dollar of average equity.'],
    identity: ['Sales appears once above and once below the line.', 'Average assets also cancels.', 'Net income ÷ average equity = ROE. Compare with the three-factor product.']
  };
  document.querySelectorAll('[data-reset]').forEach(reset => {
    const panel = reset.parentElement.parentElement;
    const output = panel.querySelector('output');
    const initial = output.textContent;
    const buttons = [...panel.querySelectorAll('[aria-pressed]')];
    function select(i){
      buttons.forEach((el,j)=>el.setAttribute('aria-pressed',String(i===j)));
      output.textContent=i<0?initial:steps[panel.dataset.teach]?.[i]??'Selected — '+buttons[i].textContent;
      panel.closest('.slide').dataset.step=i+1;
    }
    buttons.forEach((button,i)=>button.onclick=()=>select(i));
    reset.onclick=()=>select(-1);
  });
  const controls = [...document.querySelectorAll('.lab input')];
  const update = () => {
    const [m,t,l]=controls.map(el=>el.valueAsNumber);
    controls.forEach((el,i)=>el.parentElement.querySelector('output').textContent=el.valueAsNumber.toFixed(i)+(i?'×':'%'));
    document.querySelector('#roe-output').textContent=(m*t*l).toFixed(1)+'%';
    const changes=[m/10,t/1.5,l/(80/30)].map(x=>Math.abs(x-1));
    const max=Math.max(...changes);
    document.querySelector('#roe-driver').textContent=max<1e-10?'Starting multiplier = 80 ÷ 30. The model keeps full precision.':
      'Largest relative change — '+['margin','turnover','leverage'].filter((_,i)=>Math.abs(changes[i]-max)<1e-10).join(' and ');
  };
  controls.forEach(el=>el.oninput=update);
  document.querySelector('#reset-dupont').onclick=()=>{controls.forEach(el=>el.value=el.defaultValue);update()};
  update();
})();
