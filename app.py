from flask import Flask, render_template, request, redirect, flash, session
from db import *
import mysql.connector
import os
from werkzeug.security import generate_password_hash, check_password_hash
from config import *

secret_key = SECRET_KEY
usuario_admin = USUARIO_ADMIN
senha_admin = SENHA_ADMIN

app = Flask(__name__)
app.secret_key = secret_key

app.config['UPLOAD_FOLDER'] = "static/uploads/"


@app.route('/')
def index():
    
    postagens = listar_post()
    return render_template('index.html', postagens = postagens)
    

#Rota do form de postagem
@app.route('/novopost', methods=['GET', 'POST'])
def novopost():
    
    if request.method == 'GET':
        return redirect('/')
    else:
        titulo = request.form['titulo'].strip()  
        conteudo = request.form['conteudo'].strip()
        idUsuario = session['idUsuario']
        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect('/')
        post = adicionar_post(titulo, conteudo, idUsuario)
        if post:
           flash("Post realizado com sucesso")
        else:
            flash("ERRO!falha ao postar")

        return redirect('/')

#rota para editar post
@app.route('/editarpost/<int:idPost>', methods=['GET','POST'])
def editarpost(idPost):
    if 'user' not in session or 'adimin' in session:
        return redirect('/')
    
    with conectar() as conexao:
        cursor = conexao.cursor(dictionary=True)
        cursor.execute(f"SELECT idUsuario FROM post WHERE idPost = {idPost}")
        autor = cursor.fetchone()
        if not autor or autor['idUsuario'] != session['idUsuario']:
            print("Tentativa de edição não autorizada.")
            return redirect('/')

    if request.method == "GET":
        try:
             with conectar () as conexao:
                cursor = conexao.cursor(dictionary=True)
                cursor.execute(f"SELECT * FROM post WHERE idPost = {idPost}")
                post = cursor.fetchone()
                postagens = listar_post()
                return render_template('index.html', postagens = postagens, post=post)
        except mysql.connector.Error as erro:
            print(f"ERRO DE BD! Erro: {erro}")
            flash("Houve um erro! Tente mais tarede!")
            return redirect ('/')
    if request.method == "POST":
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()
        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect(f'/editarpost/{idPost}')
         
        sucesso = atualizar_post(titulo,conteudo,idPost)

        if sucesso:
            flash("Post atualizado com sucesso.")
        else:
            flash("Houve um erro ao atualizar o post.")
        return redirect('/')
        


#rota para excluir post

@app.route('/excluirpost/<int:idPost>')
def excluirpost(idPost):
        if not session:
            print("Usuário não autorizado a excluir/posts.")
            return redirect('/')
        
        try:
            with conectar() as conexao:
                cursor = conexao.cursor(dictionary=True)
                if 'admin' not in session:
                    cursor.execute(f"SELECT * FROM post WHERE idPost = {idPost}")
                    autor_post = cursor.fetchone()

                    if not autor_post or autor_post['idUsuario'] != session.get('idUsuario'):
                        print("Tentativa de exclusão não autorizada.")
                        return redirect('/')

                cursor.execute(f"DELETE FROM post WHERE idPost = {idPost}")
                conexao.commit()
                flash("Post excluído com sucesso.")
                if 'admin' in session:
                    return redirect('/dashboard')
                else:
                    return redirect('/')
                
        except mysql.connector.Error as erro:
            conexao.rollback()
            print(f"ERRO DE BD! Erro: {erro}")
            flash("Houve um erro! Tente mais tarede!")
            redirect('/')       

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == "GET":
        return render_template('login.html')
    elif request.method == "POST":
        usuario = request.form.get('user', '').strip().lower()
        senha = request.form.get('senha', '').strip()

        if not usuario or not senha:
            flash("Preencha todos os campos!")
            return redirect('/login')

        # Checa credenciais de admin (garantir que variáveis de ambiente existam)
        if usuario_admin and usuario == usuario_admin.lower() and senha == senha_admin:
            session['admin'] = True 
            return redirect('/dashboard')
        
        resultado, usuario_encontrado = verificar_usuario(usuario, senha)

        if resultado:
            if usuario_encontrado['ativo'] == 0:
                flash("Usuário inativo. Contate o administrador.")
                return redirect('/login')
            
            if usuario_encontrado['senha'] == '1234':
                session['idUsuario'] = usuario_encontrado['idUsuario']
                return render_template('nova_senha.html')
            
            session['idUsuario'] = usuario_encontrado['idUsuario']
            session['user'] = usuario_encontrado['user']
            session['foto'] = usuario_encontrado['foto']
            return redirect('/')
        else:
            flash("Usuário ou senha incorretos.")
            return redirect('/login')

@app.route('/dashboard')
def dashboard():
    if not session or "admin" not in session:
        return redirect('/')
    
    usuarios = listar_usuarios()
    posts = listar_post()
    total_posts, total_usuarios = totais()
    return render_template('dashboard.html', posts=posts, usuarios=usuarios, total_posts=total_posts, total_usuarios=total_usuarios)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == "GET":
        return render_template('register.html')
    
    elif request.method == "POST":
        nome = request.form['nome'].strip()
        usuario = request.form['user'].strip().lower()
        senha = request.form['senha'].strip()

        if not usuario or not senha or not nome:
            flash("Preencha todos os campos!")
            return redirect('/register')

    senha_hash = generate_password_hash(senha)
    
    foto = "placeholder.jpg"
    resultado, erro = adicionar_usuario(nome, usuario, senha_hash, foto)
    if resultado:
        flash("Usuário cadastrado com sucesso!")
        return redirect('/login')
    else:
        if erro.errno == 1062:
            flash("Usuário já existe! Escolha outro nome de usuário.")
            return redirect('/register')
        else:
            flash("Houve um erro ao cadastrar o usuário. Tente novamente.")
            return redirect('/register')
        

@app.route('/usuario/status/<int:id>')
def status_usuario(id):
    if not session:
        return redirect('/')
    
    sucesso = alterar_status(id)

    if sucesso:
        flash("Status alterado com sucesso.")
    else:
        flash("Houve um erro ao alterar o status.")
    
    return redirect('/dashboard')

@app.route('/usuario/excluir/<int:id>')
def excluir_usuario(id):
    if 'adm' not in session:
        return redirect('/')
    
    sucesso = delete_usuario(id)

    if sucesso:
        flash("Usuário excluído com sucesso.")
    else:
        flash("Houve um erro ao excluir o usuário.")
        
    return redirect('/dashboard')

@app.route('/usuario/novasenha', methods=['GET','POST'])
def novasenha():
    if 'idUsuario' not in session:
        return redirect('/')
    
    if request.method == 'GET':
        return render_template('nova_senha.html')
    
    if request.method == 'POST':
        senha = request.form['senha'].strip()
        confirmacao = request.form['confirmacao'].strip()
    
        if not senha or not confirmacao:
            flash("Preencha corretamente a senha")
            return render_template('nova_senha.html')
        if senha != confirmacao:
            flash("As senhas não coincidem")
            return render_template('nova_senha.html')
        if senha == '1234':
            flash("A senha precisa ser alterada!")
            return render_template('nova_senha.html')
        
        senha_hash = generate_password_hash(senha)
        idUsuario = session['idUsuario']
        sucesso = alterar_senha(senha_hash, idUsuario)
        if sucesso:
            flash("Senha alterada com sucesso!")
            if 'user' in session:
                return redirect('/perfil')
            
            return redirect('/login')
        else:
            flash("Houve um erro ao alterar a senha. Tente novamente.")
            return render_template('nova_senha.html')
        
@app.route('/perfil', methods=['GET','POST'])
def perfil():
    if 'user' not in session:
        return redirect('/')
    
    if request.method == 'GET':
        lista_usuarios = listar_usuarios()
        usuario = None
        for u in lista_usuarios:
            if u['idUsuario'] == session['idUsuario']:
                usuario = u
                break
        return render_template('perfil.html',
                                nome=usuario['nome'],
                                user=usuario['user'],
                                foto=usuario['foto'])
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        user = request.form['user'].strip().lower()
        foto = request.files['foto']
        idUsuario = session['idUsuario']
        nome_foto = ""
        
        if not nome or not user:
            flash("Preencha todos os campos!")
            return redirect('/perfil')
        if foto:
            if foto.filename == '':
                flash("Nenhum arquivo selecionado!")
                return redirect('/perfil')
            extensao = foto.filename.rsplit('.', 1)[-1].lower()
            if extensao not in ['png', 'jpg', 'webp']:
                flash("Formato de imagem inválido! Use PNG, JPG ou WEBP.")
                return redirect('/perfil')
            if len(foto. read()) > 2 * 1024 * 1024:
                flash("Arquivo muito grande! Tamanho máximo é 2MB.")
                return redirect('/perfil')
            
            foto.seek(0)
            nome_foto = f"{idUsuario}.{extensao}"

        sucesso = editar_perfil(nome, user, nome_foto, idUsuario)
        if sucesso:
            if foto:
                caminho_completo = os.path.join(app.config['UPLOAD_FOLDER'], nome_foto)
                foto.save(caminho_completo)
            flash("Dados alterados com sucesso!")
        else:
            flash("Houve um erro ao alterar os dados. Tente novamente.")

        return redirect('/perfil')
        





@app.route('/usuario/reset/<int:idUsuario>')
def reset(idUsuario):
    if 'admin' not in session:
        return redirect('/')
    
    sucesso = reset_senha(idUsuario)

    if sucesso:
        flash("Senha resetada com sucesso")
    else:
        flash("Houve um erro ao resetar a senha")
    return redirect('/dashboard')
        

        
@app.errorhandler(404)
def pagina_nao_encontrada(e):
    return render_template('erro404.html')

@app.errorhandler(500)
def pagina_nao_encontrada(e):
    return render_template('erro500.html')

if __name__ == "__main__":
    app.run(debug=True)