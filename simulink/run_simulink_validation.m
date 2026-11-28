% EE434 project - Simulink cross-validation of the IEEE 34-node feeder (MATLAB R2023a)
% Model: A. Suresh & S. Kamalasadan, "IEEE 34 Bus Distribution Feeder - Phasor Simulink Model",
% MATLAB Central File Exchange 123225 (ZIP-load version, folder "Simulink 2019b V2").
w = fullfile(getenv('USERPROFILE'),'Documents','EE434_Simulink'); if ~exist(w,'dir'), mkdir(w); end; cd(w);
if ~exist('ph.zip','file')
    websave('ph.zip','https://codeload.github.com/arunsuresh990/IEEE-34-bus-Distribution-Feeder-Phasor-Simulink-Model/zip/refs/heads/main');
    unzip('ph.zip');
end
d = dir(fullfile(w,'**','IEEE34bus_v2019b_Phasor_PI_ZIPload.slx')); cd(d(1).folder);
mdl = 'IEEE34bus_v2019b_Phasor_PI_ZIPload'; load_system(mdl);
init0 = get_param(mdl,'InitFcn');                  % contains "a=1; % Loading Factor"
R = struct('a',{},'V',{},'t',{});
for a = [1 0.7 1.5]                                % base, light, heavy load profile
    set_param(mdl,'InitFcn',regexprep(init0,'a=1;',sprintf('a=%g;',a),'once'));
    tic; out = sim(mdl); el = toc;
    try, x = out.V34; catch, x = V34; end
    if isa(x,'timeseries'), x = x.Data; elseif isstruct(x), x = x.signals.values; end
    x = squeeze(double(x)); if size(x,2) > size(x,1), x = x.'; end
    R(end+1) = struct('a',a,'V',x(end,:),'t',el); %#ok<SAGROW>
    fprintf('a=%g done in %.1f s, %d signals\n',a,el,size(x,2));
end
set_param(mdl,'InitFcn',init0);
writematrix(vertcat(R.V),'simulink_results.csv');  % rows: a=1, 0.7, 1.5; 37 nodes x 3 phases
