/// <reference path="../pb_data/types.d.ts" />
// Collection de la liste GBA : une ligne par utilisateur, qui garde ses marques, son avancement
// et son classement (voir web/sync.js). Préfixe « gba_ » : ne touche à aucune autre app.
// À déployer par la personne, à la main : copier dans pb_migrations/ puis redémarrer le service.
migrate((app) => {
  const users = app.findCollectionByNameOrId("users");
  const collection = new Collection({
    type: "base",
    name: "gba_collection",
    // Chaque utilisateur ne voit, ne crée, ne modifie et ne supprime que sa propre ligne.
    listRule: "user = @request.auth.id",
    viewRule: "user = @request.auth.id",
    createRule: "@request.auth.id != '' && user = @request.auth.id",
    // Modifier sa ligne ne doit pas la transférer à un autre compte : le champ user ne peut pas changer.
    updateRule: "user = @request.auth.id && @request.body.user:isset = false",
    deleteRule: "user = @request.auth.id",
    fields: [
      { type: "relation", name: "user", required: true, collectionId: users.id,
        cascadeDelete: true, maxSelect: 1, minSelect: 0 },
      // Environ 1540 jeux : quelques centaines de Ko au plus. Limite à 1 Mo.
      { type: "json", name: "data", required: false, maxSize: 1000000 },
      { type: "autodate", name: "created", onCreate: true, onUpdate: false },
      { type: "autodate", name: "updated", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_gba_collection_user ON gba_collection (user)"],
  });
  return app.save(collection);
}, (app) => {
  app.delete(app.findCollectionByNameOrId("gba_collection"));
});
