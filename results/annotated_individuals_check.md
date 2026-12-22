# Annotated individuals - HermiT check

Owlready2 0.51; HermiT consistent; reasoning took 1.5s.

| Individual | Inferred classes | Expectation (rdfs:comment) |
|---|---|---|
| agra | Place | Expected: nothing new. |
| delhi | Place | Expected: nothing new; located in India. |
| lahore | Place | Expected: nothing new. |
| yangon | Place | Expected: nothing new. |
| allama-iqbal | DeceasedPoet, ModernPoet, PakistanBornPoet, Shagird | Expected: Shagird, ModernPoet, PakistanBornPoet; hasDadaUstad Zauq (property chain); hasLineageAncestor Dagh, Zauq, Shah Naseer (transitive); bornInCountry Pakistan (chain). |
| bahadur-shah-zafar | ClassicalPoet, DeceasedPoet, DiedAbroadPoet, IndiaBornPoet, Shagird | Expected: Shagird, ClassicalPoet, DiedAbroadPoet (died in Myanmar = complement of {India, Pakistan}); GreatUstad is NOT expected for anyone here. |
| dagh-dehlvi | ClassicalPoet, DeceasedPoet, DelhiSchoolPoet, LineageLink, Shagird, Ustad | Expected: Ustad, Shagird, LineageLink, ClassicalPoet (b. 1831). |
| faiz-ahmad-faiz | DeceasedPoet, GhazalGo, ModernPoet, MovementPoet, MultiFormPoet, NazmNigar, PakistanBornPoet, ProgressivePoet | Expected: ModernPoet (complement of ClassicalPoet, because birthYear is functional), ProgressivePoet, MovementPoet, NazmNigar, GhazalGo, MultiFormPoet. |
| josh-malihabadi | CrossBorderPoet, DeceasedPoet, IndiaBornPoet, ModernPoet, MovementPoet, ProgressivePoet | Expected: CrossBorderPoet (born India, died Pakistan), ProgressivePoet, ModernPoet. |
| khwaja-haidar-ali-aatish | ClassicalPoet, DeceasedPoet, LucknowSchoolPoet | Expected: LucknowSchoolPoet, ClassicalPoet. Also try asserting DelhiSchoolPoet: HermiT reports an inconsistency (belongsToSchool is functional). |
| mirza-ghalib | ClassicalPoet, DeceasedPoet, DelhiSchoolPoet, GhazalGo, IndiaBornPoet, Ustad | Expected: GhazalGo, ClassicalPoet, DelhiSchoolPoet, Ustad. |
| noon-meem-rashid | DeceasedPoet, ModernPoet, MovementPoet, NazmNigar, NonGhazalPoet | Expected: NazmNigar and - thanks to the closure axiom 'wrote only {afsaana-e-shahr}' - NonGhazalPoet. Remove the closure axiom and NonGhazalPoet is no longer inferred (open-world assumption). |
| shah-naseer | ClassicalPoet, DeceasedPoet, DelhiSchoolPoet, GrandUstad, IndiaBornPoet, Ustad | Expected: Ustad, GrandUstad, ClassicalPoet, DelhiSchoolPoet. |
| sheikh-ibrahim-zauq | ClassicalPoet, DeceasedPoet, DelhiSchoolPoet, GrandUstad, IndiaBornPoet, LineageLink, Shagird, Ustad | Expected: Ustad, Shagird, LineageLink, GrandUstad, ClassicalPoet; hasLineageAncestor Shah Naseer. |
| afsaana-e-shahr-noon-meem-rashid-nazms | Nazm | Expected: Nazm. |
| dil-e-naadaan-tujhe-huaa-kyaa-hai-mirza-ghalib-ghazals | Ghazal | Expected: Ghazal (hasValue GhazalForm); makes Ghalib a GhazalGo (inverse of writtenBy). |
| gulon-men-rang-bhare-baad-e-nau-bahaar-chale-faiz-ahmad-faiz-ghazals | Ghazal | Expected: Ghazal. |
| mujh-se-pahlii-sii-mohabbat-mirii-mahbuub-na-maang-mujh-se-pahlii-sii-mohabbat-mirii-mahbuub-na-maang-faiz-ahmad-faiz-nazms | Nazm | Expected: Nazm. |
