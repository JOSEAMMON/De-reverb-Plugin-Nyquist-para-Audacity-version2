;nyquist plug-in
;version 4
;type process
;name "Quitar reverb de sala..."
;release 2.0
;author "ZCode"
;copyright "Released under the MIT License"
;control text "Reduce el eco / reverb de la sala en grabaciones de voz."
;control strength "Intensidad" float "%" 60 0 100
;control rt60 "Tiempo de reverb de la sala" float "s" 1.0 0.2 3.0
;control text "Cuarto chico 0,4 s  |  Sala grande 1 s  |  Iglesia o auditorio desde 2 s"
;control quality "Calidad" choice "4 bandas - veloz,6 bandas,8 bandas - recomendado,12 bandas - la mejor" 2
;control maxred "Reducir hasta" float "dB" 18 3 30
;control response "Tiempo de respuesta" float "ms" 5 2 20
;control output-mode "Salida" choice "Audio limpio,Solo la reverb eliminada" 0
;control text "Consejo: elige Solo la reverb eliminada para escuchar lo que se quita."

;; ====================================================================
;;  Room De-Reverb  v2.0
;;  Multiband late-reverberation suppressor for voice recordings made
;;  in large, untreated rooms.
;;
;;  How it works
;;  ------------
;;  1. The signal is split into 4-12 frequency bands (differences of 4th-order
;;     low-pass filters, so the bands add back up to the ORIGINAL exactly:
;;     with Strength = 0 the audio is returned bit-for-bit unchanged).
;;  2. In every band the short-term power P(t) is measured, and the power of
;;     the LATE REVERBERATION L(t) is estimated from the room model: reverb
;;     energy is the signal energy of the recent past, delayed by ~60 ms and
;;     spread over a tail that decays at the room's RT60 (low bands ring a
;;     little longer than high bands).
;;  3. A spectral-subtraction (Wiener-style) gain  g = sqrt(1 - a * L/P)  is
;;     applied per band, limited to "Maximum reduction", and smoothed in time.
;;     Direct sound (P >> L) passes untouched; tails (P ~ L) are attenuated.
;;  4. Stereo tracks share ONE gain per band (linked), so the image is stable.
;;
;;  Designed for speech. Long sustained sounds (organ, held notes) will be
;;  seen as reverb and attenuated: lower Strength for music.
;; ====================================================================

(setf *dr-two-pi* 6.283185307)

;; time constant (s) -> cutoff (Hz) of a one-pole low-pass
(defun dr-tc-hz (seconds) (/ 1.0 (* *dr-two-pi* seconds)))

(defun dr-cascade-lp (s n tc)
  (dotimes (i n) (setf s (lp s (dr-tc-hz tc))))
  s)

;; crossover frequencies, log-spaced between 120 Hz and ~9 kHz
(defun dr-crossovers (n sr)
  (let* ((flo 120.0)
         (fhi (min 9000.0 (* 0.42 sr)))
         (m (- n 2))
         (lst nil))
    (dotimes (k (1- n))
      (setf lst (cons (* flo (expt (/ fhi flo) (/ (float k) m))) lst)))
    (reverse lst)))

;; centre frequency of every band (used for its time constants)
(defun dr-centers (xo sr)
  (let ((res (list (/ (first xo) 1.4)))
        (prev (first xo)))
    (dolist (f (rest xo))
      (setf res (cons (sqrt (* prev f)) res))
      (setf prev f))
    (setf res (cons (min (* prev 1.5) (* 0.45 sr)) res))
    (reverse res)))

;; band_k = LP_k - LP_(k-1)  ->  the bands sum exactly to the input
(defun dr-split (sig xo)
  (let* ((lps (mapcar #'(lambda (f) (lowpass4 sig f)) xo))
         (bands (list (first lps)))
         (prev (first lps)))
    (dolist (l (rest lps))
      (setf bands (cons (diff l prev) bands))
      (setf prev l))
    (setf bands (cons (diff sig prev) bands))
    (reverse bands)))

;; gain signal for one band; bs = list of the band signal of each channel
(defun dr-band-gain (bs fc rt alpha gmin2 resp)
  (let* ((pw (if (cdr bs)
                 (scale 0.5 (sum (mult (first bs) (first bs))
                                 (mult (second bs) (second bs))))
                 (mult (first bs) (first bs))))
         (tp  (max resp (/ 2.5 fc)))                       ; power smoothing
         (rtb (* rt (max 0.6 (min 1.6 (expt (/ 1000.0 fc) 0.15)))))
         (td  (/ rtb 13.8155))                             ; energy decay constant
         (p   (lp pw (dr-tc-hz tp)))
         (l   (lp (dr-cascade-lp pw 4 0.015) (dr-tc-hz td)))   ; delayed, decaying tail
         (ratio (mult l (recip (sum p 1.0e-9))))
         (g2  (s-max gmin2 (diff 1.0 (mult alpha ratio))))
         (g   (s-sqrt g2))
         (tg  (max 0.002 (/ 1.5 fc))))
    ;; smooth the REDUCTION (1 - g): the gain starts at exactly 1.0
    (diff 1.0 (lp (diff 1.0 g) (dr-tc-hz tg)))))

(defun dr-process (chs strength rt maxred nbands resp)
  (let* ((sr (snd-srate (first chs)))
         (alpha (* 0.95 (/ strength 100.0)))
         (gmin (db-to-linear (- maxred)))
         (gmin2 (* gmin gmin))
         (xo (dr-crossovers nbands sr))
         (fcs (dr-centers xo sr))
         (all (mapcar #'(lambda (c) (dr-split c xo)) chs))
         (acc (mapcar #'(lambda (c) nil) chs)))
    (dotimes (i nbands)
      (let* ((bs (mapcar #'(lambda (cb) (nth i cb)) all))
             (g (dr-band-gain bs (nth i fcs) rt alpha gmin2 resp)))
        (setf acc (mapcar #'(lambda (a b) (cons (mult b g) a)) acc bs))))
    (mapcar #'(lambda (a) (apply #'sum a)) acc)))

(defun dr-main ()
  (let* ((chs (if (arrayp *track*)
                  (list (aref *track* 0) (aref *track* 1))
                  (list *track*)))
         (nb (nth quality '(4 6 8 12)))
         (cleaned (dr-process chs strength rt60 maxred nb (/ response 1000.0)))
         (res (if (= output-mode 1)
                  (mapcar #'(lambda (o i) (diff i o)) cleaned chs)
                  cleaned)))
    (if (cdr res) (vector (first res) (second res)) (first res))))

(dr-main)
