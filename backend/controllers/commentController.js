import { pool } from "../utils/pool.js";


export async function getCommentById(req,res) {
    const {id} = req.params;

    if(!id){
        return res.status(400).json({error:"product is required."})
    }

    try {
        const query = `SELECT * FROM comments WHERE product_id = $1 ORDER BY created_at DESC`;
        const {rows} = await pool.query(query,[id])

        res.status(200).json(rows)
    } catch (error) {
        console.error('Error fetching comments:', error);
        res.status(500).json({ error: 'Failed to fetch comments.' });
    }
}

export async function createdComment(req,res) {
    const{product_id,comment_text, commenter_name} = req.body
    if (!Number.isInteger(Number(product_id)) || Number(product_id) < 1 || typeof comment_text !== 'string' || !comment_text.trim() || comment_text.length > 2000 || (commenter_name != null && (typeof commenter_name !== 'string' || commenter_name.length > 100))) {
        return res.status(400).json({ error: 'Product ID and comment text are required.' });
    }

    try {
        const query = `INSERT INTO comments  (product_id, comment_text, commenter_name) values ($1,$2,$3) RETURNING *`
        const values = [product_id, comment_text, commenter_name || 'Anonymous'];
        const {rows} = await pool.query(query, values)
        res.status(201).json(rows[0]);
    } catch (error) {
        if (error.code === '23503') return res.status(404).json({ error: 'Product not found.' });
        console.error('Error creating comment:', error);
        res.status(500).json({ error: 'Failed to create comment.' });
    }

}
