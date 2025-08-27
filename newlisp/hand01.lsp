(load (append (env "NEWLISPDIR") "/modules/gsl.lsp"))

(set 'data (read-file "../data/polymorphism.dat"))
(replace "\\n" data " " 0)
(set 'values (map int (parse data)))
(set 'x (select values (sequence 1 (length values) 2)))
(set 'y (select values (sequence 0 (- (length values) 1) 2)))
